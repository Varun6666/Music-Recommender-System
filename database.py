import os
import json
import psycopg2
from tqdm import tqdm

# # ✅ Update this path to your MPD JSON directory
# data_dir = "/Users/varunchandrashekar/MusicRecommender/spotify_million_playlist_dataset/data"

# # ✅ Connect to your local PostgreSQL instance
# conn = psycopg2.connect(
#     dbname="spotify",         # Database name
#     user="postgres",           # Username
#     password="varun",   # Replace this
#     host="localhost",          # Default for local PostgreSQL
#     port="5432"                # Default port
# )
# cursor = conn.cursor()

# seen_tracks = set()

# # Loop through all MPD JSON files
# for filename in tqdm(sorted(os.listdir(data_dir))):
#     if filename.endswith(".json"):
#         with open(os.path.join(data_dir, filename), 'r') as f:
#             data = json.load(f)

#             for playlist in data['playlists']:
#                 # Insert into playlists table
#                 cursor.execute("""
#                     INSERT INTO playlists (pid, name, collaborative, duration_ms, modified_at,
#                     num_albums, num_artists, num_edits, num_followers, num_tracks)
#                     VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
#                     ON CONFLICT (pid) DO NOTHING
#                 """, (
#                     playlist['pid'],
#                     playlist['name'],
#                     playlist['collaborative'] == 'true',
#                     playlist['duration_ms'],
#                     playlist['modified_at'],
#                     playlist['num_albums'],
#                     playlist['num_artists'],
#                     playlist['num_edits'],
#                     playlist['num_followers'],
#                     playlist['num_tracks']
#                 ))

#                 for track in playlist['tracks']:
#                     if track['track_uri'] not in seen_tracks:
#                         cursor.execute("""
#                             INSERT INTO tracks (track_uri, track_name, album_name, album_uri,
#                             artist_name, artist_uri, duration_ms)
#                             VALUES (%s, %s, %s, %s, %s, %s, %s)
#                             ON CONFLICT (track_uri) DO NOTHING
#                         """, (
#                             track['track_uri'],
#                             track['track_name'],
#                             track['album_name'],
#                             track['album_uri'],
#                             track['artist_name'],
#                             track['artist_uri'],
#                             track['duration_ms']
#                         ))
#                         seen_tracks.add(track['track_uri'])

#                     # Insert into playlist_tracks
#                     cursor.execute("""
#                         INSERT INTO playlist_tracks (pid, track_uri, pos)
#                         VALUES (%s, %s, %s)
#                     """, (playlist['pid'], track['track_uri'], track['pos']))

#     conn.commit()  # Commit after each file

# # Close connection
# cursor.close()
# conn.close()