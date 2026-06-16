from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from database.db import init_db, get_db, db_execute, db_fetchall, db_fetchone
import csv, io, os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cle_secrete_bibliotheque")

# ── ACCUEIL ────────────────────────────────────────────────────────────────────
@app.route("/")
def accueil():
    db = get_db()
    cur = db_execute(db, """
        SELECT e.id, m.nom, m.prenom, l.titre,
               e.date_emprunt::text, e.date_retour_prevue::text
        FROM emprunts e
        JOIN membres m ON e.membre_id = m.id
        JOIN livres l ON e.livre_id = l.id
        WHERE e.statut = 'en cours'
        ORDER BY e.date_retour_prevue
    """)
    emprunts = db_fetchall(cur)
    db.close()
    return render_template("accueil.html", emprunts=emprunts)

# ── LIVRES ─────────────────────────────────────────────────────────────────────
@app.route("/livres")
def livres():
    db = get_db()
    recherche = request.args.get("q", "").strip()
    base_query = """
        SELECT l.id, l.titre, l.auteur, l.quantite,
               l.quantite - COUNT(CASE WHEN e.statut = 'en cours' THEN 1 END) AS dispo
        FROM livres l
        LEFT JOIN emprunts e ON e.livre_id = l.id
        {where}
        GROUP BY l.id, l.titre, l.auteur, l.quantite
        ORDER BY l.titre
    """
    if recherche:
        cur = db_execute(db, base_query.format(where="WHERE l.titre ILIKE ? OR l.auteur ILIKE ?"),
                         (f"%{recherche}%", f"%{recherche}%"))
    else:
        cur = db_execute(db, base_query.format(where=""))
    tous = db_fetchall(cur)
    db.close()
    return render_template("livres.html", livres=tous, recherche=recherche)

@app.route("/livres/ajouter", methods=["GET", "POST"])
def ajouter_livre():
    if request.method == "POST":
        db = get_db()
        db_execute(db, "INSERT INTO livres (titre, auteur, quantite) VALUES (?, ?, ?)",
                   (request.form["titre"], request.form["auteur"], int(request.form["quantite"])))
        db.commit()
        db.close()
        flash("Livre ajouté avec succès !", "success")
        return redirect(url_for("livres"))
    return render_template("ajouter_livre.html")

@app.route("/livres/import", methods=["GET", "POST"])
def importer_livres():
    if request.method == "POST":
        db = get_db()
        count, erreurs = 0, []
        rows = []
        if "fichier" in request.files and request.files["fichier"].filename:
            contenu = request.files["fichier"].read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(contenu))
            for i, row in enumerate(reader, 1):
                titre = row.get("titre", "").strip()
                auteur = row.get("auteur", "").strip()
                quantite = row.get("quantite", "1").strip() or "1"
                if titre and auteur:
                    rows.append((titre, auteur, int(quantite)))
                else:
                    erreurs.append(f"Ligne {i} ignorée (titre ou auteur manquant)")
        elif "saisie" in request.form and request.form["saisie"].strip():
            for i, ligne in enumerate(request.form["saisie"].strip().splitlines(), 1):
                ligne = ligne.strip()
                if not ligne: continue
                parties = [p.strip() for p in ligne.split(";")]
                if len(parties) >= 2:
                    titre, auteur = parties[0], parties[1]
                    quantite = int(parties[2]) if len(parties) >= 3 and parties[2].isdigit() else 1
                    rows.append((titre, auteur, quantite))
                else:
                    erreurs.append(f"Ligne {i} ignorée : « {ligne} »")
        for r in rows:
            db_execute(db, "INSERT INTO livres (titre, auteur, quantite) VALUES (?, ?, ?)", r)
            count += 1
        db.commit()
        db.close()
        if count: flash(f"{count} livre(s) ajouté(s) !", "success")
        for e in erreurs: flash(e, "warning")
        return redirect(url_for("livres"))
    return render_template("importer_livres.html")

@app.route("/livres/supprimer/<int:livre_id>")
def supprimer_livre(livre_id):
    db = get_db()
    cur = db_execute(db, "SELECT id FROM emprunts WHERE livre_id = ? AND statut = 'en cours'", (livre_id,))
    if db_fetchone(cur):
        flash("Impossible de supprimer : ce livre est actuellement emprunté.", "danger")
    else:
        db_execute(db, "DELETE FROM livres WHERE id = ?", (livre_id,))
        db.commit()
        flash("Livre supprimé.", "success")
    db.close()
    return redirect(url_for("livres"))

@app.route("/livres/historique/<int:livre_id>")
def historique_livre(livre_id):
    db = get_db()
    livre = db_fetchone(db_execute(db, "SELECT * FROM livres WHERE id = ?", (livre_id,)))
    emprunts = db_fetchall(db_execute(db, """
        SELECT m.nom, m.prenom, m.classe,
               e.date_emprunt::text, e.date_retour_prevue::text,
               e.date_retour_reelle::text, e.statut
        FROM emprunts e JOIN membres m ON e.membre_id = m.id
        WHERE e.livre_id = ? ORDER BY e.date_emprunt DESC
    """, (livre_id,)))
    db.close()
    return render_template("historique_livre.html", livre=livre, emprunts=emprunts)

# ── MEMBRES ────────────────────────────────────────────────────────────────────
@app.route("/membres")
def membres():
    db = get_db()
    recherche = request.args.get("q", "").strip()
    if recherche:
        cur = db_execute(db,
            "SELECT * FROM membres WHERE nom ILIKE ? OR prenom ILIKE ? OR classe ILIKE ? ORDER BY nom",
            (f"%{recherche}%", f"%{recherche}%", f"%{recherche}%"))
    else:
        cur = db_execute(db, "SELECT * FROM membres ORDER BY nom")
    tous = db_fetchall(cur)
    db.close()
    return render_template("membres.html", membres=tous, recherche=recherche)

@app.route("/membres/ajouter", methods=["GET", "POST"])
def ajouter_membre():
    if request.method == "POST":
        db = get_db()
        db_execute(db, "INSERT INTO membres (nom, prenom, classe) VALUES (?, ?, ?)",
                   (request.form["nom"], request.form["prenom"], request.form.get("classe", "")))
        db.commit()
        db.close()
        flash("Élève ajouté avec succès !", "success")
        return redirect(url_for("membres"))
    return render_template("ajouter_membre.html")

@app.route("/membres/import", methods=["GET", "POST"])
def importer_membres():
    if request.method == "POST":
        db = get_db()
        count, erreurs, rows = 0, [], []
        if "fichier" in request.files and request.files["fichier"].filename:
            contenu = request.files["fichier"].read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(contenu))
            for i, row in enumerate(reader, 1):
                nom = row.get("nom", "").strip()
                prenom = row.get("prenom", "").strip()
                classe = row.get("classe", "").strip()
                if nom and prenom:
                    rows.append((nom, prenom, classe))
                else:
                    erreurs.append(f"Ligne {i} ignorée (nom ou prénom manquant)")
        elif "saisie" in request.form and request.form["saisie"].strip():
            for i, ligne in enumerate(request.form["saisie"].strip().splitlines(), 1):
                ligne = ligne.strip()
                if not ligne: continue
                parties = [p.strip() for p in ligne.split(";")]
                if len(parties) >= 2:
                    rows.append((parties[0], parties[1], parties[2] if len(parties) >= 3 else ""))
                else:
                    erreurs.append(f"Ligne {i} ignorée : « {ligne} »")
        for r in rows:
            db_execute(db, "INSERT INTO membres (nom, prenom, classe) VALUES (?, ?, ?)", r)
            count += 1
        db.commit()
        db.close()
        if count: flash(f"{count} élève(s) ajouté(s) !", "success")
        for e in erreurs: flash(e, "warning")
        return redirect(url_for("membres"))
    return render_template("importer_membres.html")

@app.route("/membres/supprimer/<int:membre_id>")
def supprimer_membre(membre_id):
    db = get_db()
    cur = db_execute(db, "SELECT id FROM emprunts WHERE membre_id = ? AND statut = 'en cours'", (membre_id,))
    if db_fetchone(cur):
        flash("Impossible de supprimer : cet élève a un emprunt en cours.", "danger")
    else:
        db_execute(db, "DELETE FROM membres WHERE id = ?", (membre_id,))
        db.commit()
        flash("Élève supprimé.", "success")
    db.close()
    return redirect(url_for("membres"))

@app.route("/membres/historique/<int:membre_id>")
def historique_membre(membre_id):
    db = get_db()
    membre = db_fetchone(db_execute(db, "SELECT * FROM membres WHERE id = ?", (membre_id,)))
    emprunts = db_fetchall(db_execute(db, """
        SELECT l.titre, l.auteur,
               e.date_emprunt::text, e.date_retour_prevue::text,
               e.date_retour_reelle::text, e.statut
        FROM emprunts e JOIN livres l ON e.livre_id = l.id
        WHERE e.membre_id = ? ORDER BY e.date_emprunt DESC
    """, (membre_id,)))
    db.close()
    return render_template("historique_membre.html", membre=membre, emprunts=emprunts)

# ── API RECHERCHE ──────────────────────────────────────────────────────────────
@app.route("/api/recherche/eleves")
def api_recherche_eleves():
    q = request.args.get("q", "").strip()
    if not q: return jsonify([])
    db = get_db()
    cur = db_execute(db,
        "SELECT id, nom, prenom, classe FROM membres WHERE nom ILIKE ? OR prenom ILIKE ? LIMIT 8",
        (f"%{q}%", f"%{q}%"))
    res = [dict(r) for r in db_fetchall(cur)]
    db.close()
    return jsonify(res)

@app.route("/api/recherche/livres")
def api_recherche_livres():
    q = request.args.get("q", "").strip()
    if not q: return jsonify([])
    db = get_db()
    cur = db_execute(db, """
        SELECT l.id, l.titre, l.auteur,
               l.quantite - COUNT(CASE WHEN e.statut = 'en cours' THEN 1 END) AS dispo
        FROM livres l
        LEFT JOIN emprunts e ON e.livre_id = l.id
        WHERE l.titre ILIKE ? OR l.auteur ILIKE ?
        GROUP BY l.id, l.titre, l.auteur, l.quantite
        HAVING l.quantite - COUNT(CASE WHEN e.statut = 'en cours' THEN 1 END) > 0
        LIMIT 8
    """, (f"%{q}%", f"%{q}%"))
    res = [dict(r) for r in db_fetchall(cur)]
    db.close()
    return jsonify(res)

# ── EMPRUNTS ───────────────────────────────────────────────────────────────────
@app.route("/emprunts/nouveau", methods=["GET", "POST"])
def nouvel_emprunt():
    if request.method == "POST":
        db = get_db()
        db_execute(db, """
            INSERT INTO emprunts (membre_id, livre_id, date_retour_prevue, statut)
            VALUES (?, ?, ?, 'en cours')
        """, (request.form["membre_id"], request.form["livre_id"], request.form["date_retour_prevue"]))
        db.commit()
        db.close()
        flash("Emprunt enregistré !", "success")
        return redirect(url_for("accueil"))
    return render_template("nouvel_emprunt.html")

@app.route("/emprunts/retour/<int:emprunt_id>")
def retour_livre(emprunt_id):
    db = get_db()
    db_execute(db, "UPDATE emprunts SET statut='rendu', date_retour_reelle=CURRENT_DATE WHERE id=?", (emprunt_id,))
    db.commit()
    db.close()
    flash("Retour enregistré !", "success")
    return redirect(url_for("accueil"))

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=port)
