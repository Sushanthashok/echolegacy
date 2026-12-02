import sqlite3

def migrate():
    conn = sqlite3.connect("backend/echolegacy.db")
    cur = conn.cursor()
    
    # Check users columns
    user_cols = [c[1] for c in cur.execute("PRAGMA table_info(users)").fetchall()]
    if "family_id" not in user_cols:
        cur.execute("ALTER TABLE users ADD COLUMN family_id VARCHAR(36)")
        print("[+] Added family_id column to users")
    else:
        print("[*] users.family_id already exists")

    # Check stories columns
    story_cols = [c[1] for c in cur.execute("PRAGMA table_info(stories)").fetchall()]
    if "family_id" not in story_cols:
        cur.execute("ALTER TABLE stories ADD COLUMN family_id VARCHAR(36)")
        print("[+] Added family_id column to stories")
    else:
        print("[*] stories.family_id already exists")

    cur.execute("UPDATE users SET family_id = 'fam_nair_01' WHERE email LIKE '%nair%' OR email LIKE '%parvati%' OR email LIKE '%arjun%'")
    cur.execute("UPDATE stories SET family_id = 'fam_nair_01' WHERE family_id IS NULL")
    conn.commit()
    print("[+] Updated family_id data")

    # Verify users
    for row in cur.execute("SELECT id, email, role, family_id FROM users").fetchall():
        print(f"User: {row}")

    conn.close()

if __name__ == "__main__":
    migrate()
