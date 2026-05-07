import os
import subprocess
import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime

# --- CONFIGURATION ---
GITHUB_USER = "VuNgocHaiC7"
GITHUB_REPO = "MangaAssets"
GITHUB_BRANCH = "main"
LOCAL_PATH = r"E:\MangaAssets"

# Automatically find the key file in the same directory as the script
FIREBASE_KEY_PATH = os.path.join(os.path.dirname(__file__), "serviceAccountKey.json")

# Initialize Firebase
cred = credentials.Certificate(FIREBASE_KEY_PATH)
firebase_admin.initialize_app(cred)
db = firestore.client()

def get_raw_url(relative_path):
    """Generate Raw link from a relative path on GitHub"""
    formatted_path = relative_path.replace('\\', '/')
    return f"https://raw.githubusercontent.com/{GITHUB_USER}/{GITHUB_REPO}/{GITHUB_BRANCH}/{formatted_path}"

def sync_to_github():
    """Automatically perform git add, commit, and push"""
    print("--- Uploading images to GitHub ---")
    try:
        os.chdir(LOCAL_PATH)
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(["git", "commit", "-m", f"Auto sync: {datetime.now()}"], check=True)
        subprocess.run(["git", "push", "origin", GITHUB_BRANCH], check=True)
        print("GitHub upload successful!")
    except Exception as e:
        print(f"Error pushing to GitHub: {e}. Please check your Git connection.")

def scan_and_update_firestore():
    """Scan local directory and push data to Firestore"""
    print("--- Scanning directory and updating Firestore ---")
    
    # Process Covers -> Collection 'mangas'
    cover_dir = os.path.join(LOCAL_PATH, "covers")
    if os.path.exists(cover_dir):
        for file in os.listdir(cover_dir):
            if file.endswith(('.jpg', '.png', '.webp')):
                manga_slug = os.path.splitext(file)[0]
                cover_url = get_raw_url(f"covers/{file}")
                
                # Update or create new Manga document
                manga_ref = db.collection("mangas").document(manga_slug)
                manga_ref.set({
                    "title": manga_slug.replace('-', ' ').title(),
                    "coverUrl": cover_url,
                    "status": "Ongoing", # Default status
                    "createdAt": firestore.SERVER_TIMESTAMP
                }, merge=True)
                print(f"Updated cover for: {manga_slug}")

    # Process Chapters -> Collection 'chapters'
    content_dir = os.path.join(LOCAL_PATH, "contents")
    if os.path.exists(content_dir):
        for manga_slug in os.listdir(content_dir):
            manga_path = os.path.join(content_dir, manga_slug)
            if os.path.isdir(manga_path):
                for chap_name in os.listdir(manga_path):
                    chap_path = os.path.join(manga_path, chap_name)
                    if os.path.isdir(chap_path):
                        # Scan list of images in the chapter
                        pages = []
                        files = sorted(os.listdir(chap_path)) # Ensure correct order 001, 002...
                        for img in files:
                            if img.endswith(('.jpg', '.png', '.webp')):
                                pages.append(get_raw_url(f"contents/{manga_slug}/{chap_name}/{img}"))
                        
                        # Push to Firestore
                        chap_id = f"{manga_slug}_{chap_name}"
                        db.collection("chapters").document(chap_id).set({
                            "mangaId": manga_slug,
                            "chapterNumber": float(chap_name.replace('chap-', '')),
                            "title": f"Chapter {chap_name.replace('chap-', '')}",
                            "pages": pages,
                            "createdAt": firestore.SERVER_TIMESTAMP
                        })
                        print(f"Updated: {manga_slug} - {chap_name} ({len(pages)} pages)")

if __name__ == "__main__":
    sync_to_github()
    scan_and_update_firestore()
    print("--- DONE ---")