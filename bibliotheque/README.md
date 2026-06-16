# Bibliothèque Scolaire

## Installation (sur le PC serveur)

1. Installe Python : https://python.org
2. Ouvre un terminal dans ce dossier
3. `pip install flask`
4. `python app.py`

## Accès depuis les autres PC

Sur le PC qui fait tourner l'app, trouve son adresse IP :
- Windows : ouvre un terminal → tape `ipconfig` → note l'adresse IPv4 (ex: 192.168.1.42)
- Mac/Linux : `ifconfig` ou `ip a`

Depuis n'importe quel PC du même réseau Wi-Fi/Ethernet :
→ Ouvre un navigateur et tape : http://192.168.1.42:5000

## Fonctionnalités
- Ajouter des livres et élèves (un par un ou en masse via CSV/saisie rapide)
- Enregistrer et gérer les emprunts
- Historique par livre et par élève
- Recherche rapide partout
