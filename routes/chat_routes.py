from flask import Blueprint, request, jsonify, redirect, url_for
from flask_login import login_required, current_user

from extensions import db
from models import Item, Conversation, Message

chat_bp = Blueprint('chat', __name__)


def get_conversation_or_none(item_id):
    item = Item.query.get_or_404(item_id)
    if item.owner_id == current_user.id:
        return None, item  # Owner cannot chat with self
    conv = Conversation.query.filter_by(item_id=item_id, renter_id=current_user.id).first()
    return conv, item


def get_or_create_conversation(item_id):
    conv, item = get_conversation_or_none(item_id)
    if conv is not None:
        return conv, item
    if item.owner_id == current_user.id:
        return None, item
    conv = Conversation(item_id=item_id, renter_id=current_user.id)
    db.session.add(conv)
    db.session.commit()
    return conv, item


@chat_bp.route('/item/<int:item_id>/conversations', methods=['GET'])
@login_required
def list_conversations(item_id):
    item = Item.query.get_or_404(item_id)
    if item.owner_id != current_user.id:
        return jsonify({'error': 'Only the item owner can list conversations'}), 403
    convs = Conversation.query.filter_by(item_id=item_id).order_by(Conversation.created_at.desc()).all()
    result = []
    for c in convs:
        last_msg = c.messages[-1] if c.messages else None
        result.append({
            'id': c.id,
            'renter_id': c.renter_id,
            'renter_username': c.renter.username,
            'last_message': last_msg.body[:80] + '...' if last_msg and len(last_msg.body) > 80 else (last_msg.body if last_msg else ''),
            'last_at': last_msg.created_at.isoformat() if last_msg and last_msg.created_at else None,
        })
    return jsonify({'conversations': result})


@chat_bp.route('/item/<int:item_id>/messages', methods=['GET'])
@login_required
def get_messages(item_id):
    item = Item.query.get_or_404(item_id)
    conversation_id = request.args.get('conversation_id', type=int)

    if item.owner_id == current_user.id:
        # Owner: must pass conversation_id and it must be for their item
        if not conversation_id:
            return jsonify({'error': 'conversation_id required for owner'}), 400
        conv = Conversation.query.filter_by(id=conversation_id, item_id=item_id).first()
        if not conv or conv.item.owner_id != current_user.id:
            return jsonify({'error': 'Conversation not found'}), 404
    else:
        # Renter: their single conversation for this item
        conv = Conversation.query.filter_by(item_id=item_id, renter_id=current_user.id).first()
        if not conv:
            return jsonify({'messages': []})

    messages = [
        {
            'id': m.id,
            'sender_id': m.sender_id,
            'body': m.body,
            'created_at': m.created_at.isoformat() if m.created_at else None,
            'is_mine': m.sender_id == current_user.id
        }
        for m in conv.messages
    ]
    return jsonify({'messages': messages})


@chat_bp.route('/item/<int:item_id>/send', methods=['POST'])
@login_required
def send_message(item_id):
    item = Item.query.get_or_404(item_id)
    data = request.get_json(silent=True) or {}
    conversation_id = request.form.get('conversation_id', type=int) or data.get('conversation_id')
    body = (request.form.get('body') or data.get('body') or '').strip()

    if not body:
        return jsonify({'error': 'Message cannot be empty'}), 400

    if item.owner_id == current_user.id:
        # Owner replying: must specify which conversation
        if not conversation_id:
            return jsonify({'error': 'conversation_id required when replying as owner'}), 400
        conv = Conversation.query.filter_by(id=conversation_id, item_id=item_id).first()
        if not conv or conv.item.owner_id != current_user.id:
            return jsonify({'error': 'Conversation not found'}), 404
    else:
        # Renter: get or create their conversation
        conv, _ = get_or_create_conversation(item_id)
        if conv is None:
            return jsonify({'error': 'Invalid conversation'}), 403

    msg = Message(conversation_id=conv.id, sender_id=current_user.id, body=body)
    db.session.add(msg)
    db.session.commit()
    return jsonify({
        'id': msg.id,
        'body': msg.body,
        'created_at': msg.created_at.isoformat() if msg.created_at else None,
        'is_mine': True
    })
