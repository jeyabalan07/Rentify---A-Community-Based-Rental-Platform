import os
import uuid
from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user

from config import Config
from extensions import db
from models import Item, ItemPhoto, Booking

items_bp = Blueprint('items', __name__)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif', 'webp'}


@items_bp.route('/new', methods=['GET', 'POST'])
@login_required
def add_item():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        price_str = request.form.get('price_per_day', '')
        location = request.form.get('location', '').strip()
        avail_start_str = request.form.get('availability_start', '')
        avail_end_str = request.form.get('availability_end', '')

        if not name or not category or not price_str or not avail_start_str or not avail_end_str:
            flash('Please fill in name, category, price, and availability dates.', 'error')
            return render_template('items/add_item.html')

        try:
            price = float(price_str)
            if price <= 0:
                raise ValueError('Price must be positive')
        except ValueError:
            flash('Please enter a valid price.', 'error')
            return render_template('items/add_item.html')

        try:
            availability_start = datetime.strptime(avail_start_str, '%Y-%m-%d').date()
            availability_end = datetime.strptime(avail_end_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Please enter valid dates (YYYY-MM-DD).', 'error')
            return render_template('items/add_item.html')

        if availability_end < availability_start:
            flash('Availability end date must be on or after start date.', 'error')
            return render_template('items/add_item.html')

        item = Item(
            owner_id=current_user.id,
            name=name,
            category=category,
            description=description or None,
            price_per_day=price,
            location=location or None,
            availability_start=availability_start,
            availability_end=availability_end
        )
        db.session.add(item)
        db.session.flush()

        for file in request.files.getlist('photos'):
            if file and file.filename and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                filename = f"{uuid.uuid4().hex}.{ext}"
                filepath = Config.UPLOAD_DIR / filename
                file.save(str(filepath))
                photo = ItemPhoto(item_id=item.id, filename=filename)
                db.session.add(photo)

        db.session.commit()
        flash('Item listed successfully.', 'success')
        return redirect(url_for('items.detail', item_id=item.id))

    return render_template('items/add_item.html')


@items_bp.route('/<int:item_id>')
def detail(item_id):
    item = Item.query.get_or_404(item_id)
    has_booked = False
    if current_user.is_authenticated:
        booking = Booking.query.filter_by(user_id=current_user.id, item_id=item.id).first()
        has_booked = booking is not None
    return render_template('items/item_detail.html', item=item, has_booked=has_booked)


@items_bp.route('/<int:item_id>/book', methods=['POST'])
@login_required
def book_item(item_id):
    item = Item.query.get_or_404(item_id)
    if item.owner_id == current_user.id:
        flash('You cannot book your own item.', 'error')
        return redirect(url_for('items.detail', item_id=item_id))

    existing = Booking.query.filter_by(user_id=current_user.id, item_id=item.id).first()
    if not existing:
        booking = Booking(user_id=current_user.id, item_id=item.id)
        db.session.add(booking)
        db.session.commit()

    flash('Booking successful.', 'success')
    return redirect(url_for('items.detail', item_id=item_id))


@items_bp.route('/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_item(item_id):
    item = Item.query.get_or_404(item_id)
    if item.owner_id != current_user.id:
        flash('You can only edit your own items.', 'error')
        return redirect(url_for('items.detail', item_id=item_id))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        price_str = request.form.get('price_per_day', '')
        location = request.form.get('location', '').strip()
        avail_start_str = request.form.get('availability_start', '')
        avail_end_str = request.form.get('availability_end', '')

        if not name or not category or not price_str or not avail_start_str or not avail_end_str:
            flash('Please fill in name, category, price, and availability dates.', 'error')
            return render_template('items/add_item.html', item=item)

        try:
            price = float(price_str)
            if price <= 0:
                raise ValueError('Price must be positive')
        except ValueError:
            flash('Please enter a valid price.', 'error')
            return render_template('items/add_item.html', item=item)

        try:
            availability_start = datetime.strptime(avail_start_str, '%Y-%m-%d').date()
            availability_end = datetime.strptime(avail_end_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Please enter valid dates (YYYY-MM-DD).', 'error')
            return render_template('items/add_item.html', item=item)

        if availability_end < availability_start:
            flash('Availability end date must be on or after start date.', 'error')
            return render_template('items/add_item.html', item=item)

        item.name = name
        item.category = category
        item.description = description or None
        item.price_per_day = price
        item.location = location or None
        item.availability_start = availability_start
        item.availability_end = availability_end

        for file in request.files.getlist('photos'):
            if file and file.filename and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                filename = f"{uuid.uuid4().hex}.{ext}"
                filepath = Config.UPLOAD_DIR / filename
                file.save(str(filepath))
                photo = ItemPhoto(item_id=item.id, filename=filename)
                db.session.add(photo)

        db.session.commit()
        flash('Item updated successfully.', 'success')
        return redirect(url_for('items.detail', item_id=item.id))

    return render_template('items/add_item.html', item=item)
