from fastapi import HTTPException

from category import repository
from category.model import Attribute, Category
from common import commit_or_409, get_or_404
from condition.service import to_stored_expression

DUPLICATED = '같은 이름의 분류가 이미 있습니다.'

def check_attribute_names(attributes):
    names = [attribute.name for attribute in attributes]
    if len(names) != len(set(names)):
        raise HTTPException(422, '한 분류 안에서 속성 이름은 겹칠 수 없습니다.')

def update_attributes(db, category, requests):
    remaining = {attribute.attribute_id: attribute for attribute in category.attributes}
    updates, additions = [], []

    for request in requests:
        if request.attribute_id is None:
            additions.append(request)
            continue

        attribute = remaining.pop(request.attribute_id, None)
        if attribute is None:
            raise HTTPException(422, f'이 분류의 속성이 아닙니다: {request.attribute_id}')
        if attribute.attr_type != request.attr_type and repository.has_values(db, attribute.attribute_id):
            raise HTTPException(409, f'값이 입력된 속성의 자료형은 바꿀 수 없습니다: {attribute.name}')
        updates.append((attribute, request))

    # 삭제를 먼저 반영해야 같은 이름의 속성을 바로 다시 추가할 수 있다.
    for attribute in remaining.values():
        category.attributes.remove(attribute)
    db.flush()

    for attribute, request in updates:
        attribute.name = request.name
        attribute.attr_type = request.attr_type
        attribute.is_required = request.is_required
    for request in additions:
        category.attributes.append(Attribute(**request.model_dump(exclude={'attribute_id'})))

def get_categories(db):
    return repository.find_all(db)

def create_category(db, request):
    check_attribute_names(request.attributes)
    if any(attribute.attribute_id is not None for attribute in request.attributes):
        raise HTTPException(422, '새 분류의 속성에는 attribute_id를 지정할 수 없습니다.')

    category = Category(
        name=request.name,
        default_condition=to_stored_expression(db, request.default_condition),
        attributes=[Attribute(**a.model_dump(exclude={'attribute_id'})) for a in request.attributes]
    )
    db.add(category)
    commit_or_409(db, DUPLICATED)
    return category

def update_category(db, category_id, request):
    category = get_or_404(db, Category, category_id, '분류')
    check_attribute_names(request.attributes)
    default_condition = to_stored_expression(db, request.default_condition)

    update_attributes(db, category, request.attributes)
    category.name = request.name
    category.default_condition = default_condition
    commit_or_409(db, '같은 이름의 분류나 속성이 이미 있습니다.')
    return category

def delete_category(db, category_id):
    category = get_or_404(db, Category, category_id, '분류')
    if repository.has_goals(db, category_id):
        raise HTTPException(409, '목표가 있는 분류는 삭제할 수 없습니다.')

    db.delete(category)
    commit_or_409(db, '목표가 있는 분류는 삭제할 수 없습니다.')
