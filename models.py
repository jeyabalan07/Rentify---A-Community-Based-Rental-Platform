from extensions import db


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    items = db.relationship('Item', backref='owner', lazy=True)
    conversations_as_renter = db.relationship(
        'Conversation', backref='renter', lazy=True, foreign_keys='Conversation.renter_id'
    )
    messages = db.relationship('Message', backref='sender', lazy=True)

    # Flask-Login required (no UserMixin): implement these so login_user/current_user work
    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)


class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price_per_day = db.Column(db.Float, nullable=False)
    location = db.Column(db.String(150))

    availability_start = db.Column(db.Date, nullable=False)
    availability_end = db.Column(db.Date, nullable=False)

    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    photos = db.relationship('ItemPhoto', backref='item', lazy=True, cascade='all, delete-orphan')
    conversations = db.relationship('Conversation', backref='item', lazy=True)


class ItemPhoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)

    filename = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())


class Conversation(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)
    renter_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    messages = db.relationship('Message', backref='conversation', lazy=True, cascade='all, delete-orphan')

    __table_args__ = (
        db.UniqueConstraint('item_id', 'renter_id', name='unique_conversation_per_item_renter'),
    )


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    conversation_id = db.Column(db.Integer, db.ForeignKey('conversation.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)

    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    user = db.relationship('User', backref=db.backref('bookings', lazy=True))
    item = db.relationship('Item', backref=db.backref('bookings', lazy=True))

    __table_args__ = (
        db.UniqueConstraint('user_id', 'item_id', name='unique_booking_per_user_item'),
    )
