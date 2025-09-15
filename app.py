from flask import Flask, render_template, request, redirect
from sqlalchemy import create_engine, text
import pandas as pd
import joblib
from gensim.models import Word2Vec
import time

# Load models
model = joblib.load("hybrid_recommender.pkl")
features = joblib.load("feature_list.pkl")
model_w2v = Word2Vec.load("word2vec.model")

# W2V similarity helper
def get_w2v_score(candidate_track, playlist_tracks):
    sims = [
        model_w2v.wv.similarity(candidate_track, pt)
        for pt in playlist_tracks
        if candidate_track != pt and candidate_track in model_w2v.wv and pt in model_w2v.wv
    ]
    return sum(sims) / len(sims) if sims else 0.0

# Flask app
app = Flask(__name__)
engine = create_engine("postgresql://postgres:varun@localhost:5432/spotify", echo=False)

@app.route('/')
def index():
    return redirect('/login')

@app.route('/signup', methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        with engine.begin() as conn:
            max_pid = conn.execute(text("SELECT MAX(pid) FROM playlists")).scalar() or 0
            new_pid = max_pid + 1
            conn.execute(text("INSERT INTO playlists (pid, name) VALUES (:pid, :name)"),
                         {"pid": new_pid, "name": name})
        return redirect(f"/home?pid={new_pid}")
    return render_template("signup.html")

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        pid = request.form["pid"]
        return redirect(f"/home?pid={pid}")
    return render_template("login.html")

@app.route('/logout')
def logout():
    return redirect("/login")

@app.route('/home')
def home():
    pid = request.args.get("pid")

    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT t.track_uri, t.track_name, t.artist_name
            FROM playlist_tracks pt
            JOIN tracks t ON pt.track_uri = t.track_uri
            WHERE pt.pid = :pid
            ORDER BY pt.pos
        """), {"pid": pid})
        keys = result.keys()
        playlist = [dict(zip(keys, row)) for row in result.fetchall()]

    return render_template("home.html", pid=pid, playlist=playlist)

@app.route('/search', methods=["POST"])
def search():
    pid = request.form["pid"]
    query = request.form["query"]

    with engine.connect() as conn:
        result = conn.execute(text("""
            SELECT track_uri, track_name, artist_name
            FROM tracks
            WHERE track_name ILIKE :q OR artist_name ILIKE :q
            LIMIT 10
        """), {"q": f"%{query}%"})
        keys = result.keys()
        results = [dict(zip(keys, row)) for row in result.fetchall()]

        # Also fetch current playlist
        pl_result = conn.execute(text("""
            SELECT t.track_uri, t.track_name, t.artist_name
            FROM playlist_tracks pt
            JOIN tracks t ON pt.track_uri = t.track_uri
            WHERE pt.pid = :pid
            ORDER BY pt.pos
        """), {"pid": pid})
        pl_keys = pl_result.keys()
        playlist = [dict(zip(pl_keys, row)) for row in pl_result.fetchall()]

    return render_template("home.html", pid=pid, playlist=playlist, results=results)

@app.route('/subscribe', methods=["POST"])
def subscribe():
    pid = request.form["pid"]
    track_uri = request.form["track_uri"]

    with engine.begin() as conn:
        pos = conn.execute(text("SELECT MAX(pos) FROM playlist_tracks WHERE pid = :pid"),
                           {"pid": pid}).scalar()
        pos = (pos or -1) + 1
        conn.execute(text("""
            INSERT INTO playlist_tracks (pid, track_uri, pos)
            VALUES (:pid, :track_uri, :pos)
        """), {"pid": pid, "track_uri": track_uri, "pos": pos})

    return redirect(f"/home?pid={pid}")


@app.route('/recommend', methods=["POST"])
def recommend():
    import time
    start_time = time.time()

    pid = request.form["pid"]

    with engine.connect() as conn:
        # 1. Fetch candidate tracks + playlist-level metadata
        result = conn.execute(text("""
            SELECT t.track_uri, t.track_name, t.artist_name, t.duration_ms, t.year_score,
                   p.num_followers, p.num_artists, p.num_albums
            FROM tracks t
            CROSS JOIN playlists p
            WHERE t.track_uri NOT IN (
                SELECT pt.track_uri FROM playlist_tracks pt WHERE pt.pid = :pid
            )
            AND p.pid = :pid
            LIMIT 100
        """), {"pid": pid})

        keys = result.keys()
        candidates = [dict(zip(keys, row)) for row in result.fetchall()]

        # 2. Get playlist tracks for Word2Vec context
        pl_result = conn.execute(text("SELECT track_uri FROM playlist_tracks WHERE pid = :pid"), {"pid": pid})
        playlist_tracks = [row[0] for row in pl_result.fetchall()]

    if not playlist_tracks:
        return render_template("recommendations.html", recommendations=[], pid=pid)

    # 3. Score each track
    recommendations = []
    for track in candidates:
        w2v_score = get_w2v_score(track["track_uri"], playlist_tracks)

        track_features = {
            "w2v_score": w2v_score,
            "track_duration": track.get("duration_ms", 0),
            "year_score": track.get("year_score", 0),
            "num_followers": track.get("num_followers", 0),
            "num_artists": track.get("num_artists", 0),
            "num_albums": track.get("num_albums", 0),
        }

        input_vector = [track_features.get(f, 0) for f in features]
        score = model.predict_proba([input_vector])[0][1]

        recommendations.append({
            "track_uri": track["track_uri"],
            "track_name": track["track_name"],
            "artist_name": track["artist_name"],
            "score": score
        })

    top_recs = sorted(recommendations, key=lambda x: x["score"], reverse=True)[:10]

    end_time = time.time()
    print(f"Recommendation generated in {end_time - start_time:.2f} seconds")

    return render_template("recommendations.html", recommendations=top_recs, pid=pid, response_time=round(end_time - start_time, 2))

if __name__ == "__main__":
    app.run(debug=True)