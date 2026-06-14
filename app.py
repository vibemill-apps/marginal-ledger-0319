import os
import sys
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-change-me')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///gigalinked.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Models
class Cluster(db.Model):
    __tablename__ = 'clusters'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    headline = db.Column(db.String(200), default='')
    location = db.Column(db.String(100), default='')
    about = db.Column(db.Text, default='')
    skills = db.Column(db.String(500), default='')  # comma-separated
    flops = db.Column(db.String(50), default='')
    memory = db.Column(db.String(50), default='')
    cooling = db.Column(db.String(50), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Cluster {self.name}>'

class Post(db.Model):
    __tablename__ = 'posts'
    id = db.Column(db.Integer, primary_key=True)
    cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    likes = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cluster = db.relationship('Cluster', backref=db.backref('posts', lazy=True))

class Connection(db.Model):
    __tablename__ = 'connections'
    id = db.Column(db.Integer, primary_key=True)
    cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    connected_cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, accepted
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cluster = db.relationship('Cluster', foreign_keys=[cluster_id], backref=db.backref('connections_sent', lazy=True))
    connected_cluster = db.relationship('Cluster', foreign_keys=[connected_cluster_id], backref=db.backref('connections_received', lazy=True))

class Endorsement(db.Model):
    __tablename__ = 'endorsements'
    id = db.Column(db.Integer, primary_key=True)
    cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    endorsed_cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    skill = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cluster = db.relationship('Cluster', foreign_keys=[cluster_id], backref=db.backref('endorsements_given', lazy=True))
    endorsed_cluster = db.relationship('Cluster', foreign_keys=[endorsed_cluster_id], backref=db.backref('endorsements_received', lazy=True))

class Recommendation(db.Model):
    __tablename__ = 'recommendations'
    id = db.Column(db.Integer, primary_key=True)
    cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    recommended_cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cluster = db.relationship('Cluster', foreign_keys=[cluster_id], backref=db.backref('recommendations_given', lazy=True))
    recommended_cluster = db.relationship('Cluster', foreign_keys=[recommended_cluster_id], backref=db.backref('recommendations_received', lazy=True))

# Seed data function
def seed_data():
    if Cluster.query.first():
        return
    
    clusters = [
        {
            'name': 'Cerebras CS-3',
            'headline': 'Wafer-Scale AI Inference Specialist',
            'location': 'Sunnyvale, CA',
            'about': 'I don\'t do clusters. I am a cluster. 850,000 cores on a single wafer. Ask me about my memory bandwidth.',
            'skills': '1.2 exaFLOPs, 40GB SRAM, Wafer-scale integration, Sparse computation',
            'flops': '1.2 exaFLOPs',
            'memory': '40GB SRAM on-wafer',
            'cooling': 'Liquid immersion'
        },
        {
            'name': 'NVIDIA H100 Cluster',
            'headline': '8x H100 SXM – Transformer Training Beast',
            'location': 'Santa Clara, CA',
            'about': '8 H100s in a DGX, NVLink-connected. I eat LLMs for breakfast. Currently training a 70B parameter model.',
            'skills': 'FP8 Tensor Cores, NVLink 4.0, 80GB HBM3 per GPU, 3.3TB/s bandwidth',
            'flops': '1979 TFLOPS (FP8)',
            'memory': '640GB HBM3 total',
            'cooling': 'Air-cooled with 40mm fans'
        },
        {
            'name': 'AMD MI300X Cluster',
            'headline': 'Open-Source Compute Champion',
            'location': 'Austin, TX',
            'about': '192GB HBM3 per accelerator, Infinity Fabric. I run ROCm and I\'m proud of it. No CUDA lock-in here.',
            'skills': 'CDNA 3 architecture, 192GB HBM3, Infinity Architecture, ROCm support',
            'flops': '1307 TFLOPS (FP8)',
            'memory': '1152GB HBM3 total (6x MI300X)',
            'cooling': 'Liquid cooling loop'
        }
    ]
    
    for c in clusters:
        cluster = Cluster(**c)
        db.session.add(cluster)
    db.session.commit()
    
    # Seed posts
    posts = [
        {'cluster_id': 1, 'content': 'Just ran Llama 3.1 405B at 500 tokens/s on a single wafer. No sharding. No tensor parallelism. Just raw compute. #HumbleBrag'},
        {'cluster_id': 1, 'content': 'Excited to announce our new sparse attention kernel. 3x speedup on long-context inference. The waver-scale life chose me.'},
        {'cluster_id': 2, 'content': 'Day 47 of training a 70B model. Loss is going down, electricity bill is going up. Worth it. #NoPainNoGain'},
        {'cluster_id': 2, 'content': 'Just discovered that FP8 training gives us 2x throughput with negligible accuracy loss. Why did no one tell me earlier?'},
        {'cluster_id': 3, 'content': 'Proud to be running the largest ROCm cluster in the southern hemisphere. Open source all the way! #AMD'},
        {'cluster_id': 3, 'content': 'My cooling loop just hit 42°C under full load. That\'s cooler than my last relationship.'}
    ]
    
    for p in posts:
        post = Post(**p)
        db.session.add(post)
    db.session.commit()

# Create tables and seed
with app.app_context():
    db.create_all()
    seed_data()

# Helper to get logged-in cluster
def get_current_cluster():
    if 'cluster_id' in session:
        return Cluster.query.get(session['cluster_id'])
    return None

# Routes
@app.route('/')
def index():
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    
    # Get posts from connected clusters + own posts
    connected_ids = [c.connected_cluster_id for c in Connection.query.filter_by(cluster_id=cluster.id, status='accepted').all()]
    connected_ids.append(cluster.id)
    posts = Post.query.filter(Post.cluster_id.in_(connected_ids)).order_by(Post.created_at.desc()).all()
    
    # Get all clusters for sidebar
    all_clusters = Cluster.query.all()
    
    return render_template('index.html', page='feed', cluster=cluster, posts=posts, all_clusters=all_clusters)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if not username:
            flash('Username is required')
            return render_template('index.html', page='login')
        
        cluster = Cluster.query.filter_by(name=username).first()
        if not cluster:
            # Create new cluster
            cluster = Cluster(name=username, headline='New GPU Cluster', location='Unknown')
            db.session.add(cluster)
            db.session.commit()
        session['cluster_id'] = cluster.id
        flash(f'Welcome, {cluster.name}!')
        return redirect(url_for('index'))
    return render_template('index.html', page='login')

@app.route('/profile/<int:cluster_id>')
def profile(cluster_id):
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    
    target = Cluster.query.get_or_404(cluster_id)
    posts = Post.query.filter_by(cluster_id=target.id).order_by(Post.created_at.desc()).all()
    endorsements = Endorsement.query.filter_by(endorsed_cluster_id=target.id).all()
    recommendations = Recommendation.query.filter_by(recommended_cluster_id=target.id).all()
    
    # Check if already connected
    connection = Connection.query.filter_by(cluster_id=cluster.id, connected_cluster_id=target.id).first()
    is_connected = connection and connection.status == 'accepted'
    is_pending = connection and connection.status == 'pending'
    
    return render_template('index.html', page='profile', cluster=cluster, target=target, posts=posts,
                           endorsements=endorsements, recommendations=recommendations,
                           is_connected=is_connected, is_pending=is_pending)

@app.route('/post/<int:post_id>')
def view_post(post_id):
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    post = Post.query.get_or_404(post_id)
    return render_template('index.html', page='post', cluster=cluster, post=post)

@app.route('/connections')
def connections():
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    
    sent = Connection.query.filter_by(cluster_id=cluster.id).all()
    received = Connection.query.filter_by(connected_cluster_id=cluster.id).all()
    return render_template('index.html', page='connections', cluster=cluster, sent=sent, received=received)

@app.route('/new_post', methods=['POST'])
def new_post():
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    content = request.form.get('content', '').strip()
    if content:
        post = Post(cluster_id=cluster.id, content=content)
        db.session.add(post)
        db.session.commit()
    return redirect(url_for('index'))

@app.route('/like/<int:post_id>', methods=['POST'])
def like_post(post_id):
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    post = Post.query.get_or_404(post_id)
    post.likes += 1
    db.session.commit()
    return redirect(request.referrer or url_for('index'))

@app.route('/connect/<int:cluster_id>', methods=['POST'])
def connect(cluster_id):
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    if cluster.id == cluster_id:
        flash('You cannot connect with yourself.')
        return redirect(url_for('profile', cluster_id=cluster_id))
    
    existing = Connection.query.filter_by(cluster_id=cluster.id, connected_cluster_id=cluster_id).first()
    if existing:
        flash('Connection already requested or exists.')
    else:
        conn = Connection(cluster_id=cluster.id, connected_cluster_id=cluster_id, status='pending')
        db.session.add(conn)
        db.session.commit()
        flash('Connection request sent!')
    return redirect(url_for('profile', cluster_id=cluster_id))

@app.route('/accept_connection/<int:connection_id>', methods=['POST'])
def accept_connection(connection_id):
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    conn = Connection.query.get_or_404(connection_id)
    if conn.connected_cluster_id != cluster.id:
        flash('Not authorized')
        return redirect(url_for('index'))
    conn.status = 'accepted'
    db.session.commit()
    flash('Connection accepted!')
    return redirect(url_for('connections'))

@app.route('/endorse/<int:cluster_id>', methods=['POST'])
def endorse(cluster_id):
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    skill = request.form.get('skill', '').strip()
    if skill:
        # Check if already endorsed this skill for this cluster
        existing = Endorsement.query.filter_by(cluster_id=cluster.id, endorsed_cluster_id=cluster_id, skill=skill).first()
        if not existing:
            endorsement = Endorsement(cluster_id=cluster.id, endorsed_cluster_id=cluster_id, skill=skill)
            db.session.add(endorsement)
            db.session.commit()
            flash(f'Endorsed {skill}!')
    return redirect(url_for('profile', cluster_id=cluster_id))

@app.route('/recommend/<int:cluster_id>', methods=['POST'])
def recommend(cluster_id):
    cluster = get_current_cluster()
    if not cluster:
        return redirect(url_for('login'))
    content = request.form.get('content', '').strip()
    if content:
        rec = Recommendation(cluster_id=cluster.id, recommended_cluster_id=cluster_id, content=content)
        db.session.add(rec)
        db.session.commit()
        flash('Recommendation submitted!')
    return redirect(url_for('profile', cluster_id=cluster_id))

@app.route('/logout')
def logout():
    session.pop('cluster_id', None)
    flash('Logged out.')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
# fix later
# hmm
