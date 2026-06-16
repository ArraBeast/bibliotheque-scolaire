import os
import sqlite3

# Railway fournit automatiquement DATABASE_URL quand tu ajoutes PostgreSQL
DATABASE_URL = os.environ.get("DATABASE_URL")

# ── Détection : PostgreSQL (Railway) ou SQLite (local) ────────────────────────
def use_postgres():
    return DATABASE_URL is not None

# ── Connexion ──────────────────────────────────────────────────────────────────
def get_db():
    if use_postgres():
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(DATABASE_URL)
        conn.autocommit = False
        return conn
    else:
        DATABASE = os.path.join(os.path.dirname(__file__), "bibliotheque.db")
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        return conn

# ── Exécution de requêtes (uniforme SQLite + PostgreSQL) ──────────────────────
def _adapt_query(query):
    """Retire les casts PostgreSQL (::text) pour SQLite."""
    import re
    if not use_postgres():
        query = re.sub(r"::(text|date|integer)", "", query)
        query = query.replace("ILIKE", "LIKE")
    return query

def db_execute(conn, query, params=()):
    """Exécute une requête et retourne le curseur."""
    if use_postgres():
        # PostgreSQL utilise %s au lieu de ? pour les paramètres
        query = query.replace("?", "%s")
        cur = conn.cursor(cursor_factory=__import__("psycopg2").extras.RealDictCursor)
    else:
        cur = conn.cursor()
    query = _adapt_query(query)
    cur.execute(query, params)
    return cur

def db_fetchall(cur):
    return cur.fetchall()

def db_fetchone(cur):
    return cur.fetchone()

# ── Création des tables ────────────────────────────────────────────────────────
def init_db():
    conn = get_db()
    if use_postgres():
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS livres (
                id SERIAL PRIMARY KEY,
                titre TEXT NOT NULL,
                auteur TEXT NOT NULL,
                quantite INTEGER DEFAULT 1
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS membres (
                id SERIAL PRIMARY KEY,
                nom TEXT NOT NULL,
                prenom TEXT NOT NULL,
                classe TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS emprunts (
                id SERIAL PRIMARY KEY,
                membre_id INTEGER NOT NULL REFERENCES membres(id),
                livre_id INTEGER NOT NULL REFERENCES livres(id),
                date_emprunt DATE DEFAULT CURRENT_DATE,
                date_retour_prevue DATE,
                date_retour_reelle DATE,
                statut TEXT DEFAULT 'en cours'
            )
        """)
        conn.commit()
        cur.close()
    else:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS livres (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titre TEXT NOT NULL,
                auteur TEXT NOT NULL,
                quantite INTEGER DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS membres (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                prenom TEXT NOT NULL,
                classe TEXT
            );
            CREATE TABLE IF NOT EXISTS emprunts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                membre_id INTEGER NOT NULL,
                livre_id INTEGER NOT NULL,
                date_emprunt TEXT DEFAULT (DATE('now')),
                date_retour_prevue TEXT,
                date_retour_reelle TEXT,
                statut TEXT DEFAULT 'en cours',
                FOREIGN KEY (membre_id) REFERENCES membres(id),
                FOREIGN KEY (livre_id) REFERENCES livres(id)
            );
        """)
        conn.commit()
    conn.close()
