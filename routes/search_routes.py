from flask import Blueprint, render_template, request

from extensions import db
from models import Item

search_bp = Blueprint('search', __name__)


@search_bp.route('/')
def index():
    category = request.args.get('category', '').strip()
    location = request.args.get('location', '').strip()
    view = request.args.get('view', 'grid')

    query = Item.query
    if category:
        query = query.filter(Item.category.ilike(f'%{category}%'))
    if location:
        query = query.filter(Item.location.ilike(f'%{location}%'))
    items = query.order_by(Item.created_at.desc()).all()

    categories = db.session.query(Item.category).distinct().all()
    categories = sorted(set(c[0] for c in categories if c[0]))

    return render_template(
        'items/item_list.html',
        items=items,
        categories=categories,
        selected_category=category,
        selected_location=location,
        view=view
    )
