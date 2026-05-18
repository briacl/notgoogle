# 🌐 TP : Coder son Propre Navigateur Web en Python
> **Du Terminal au Web Sécurisé et Interactif Rétro**

---

## 📖 Introduction

Dans ce TP, tu vas construire un outil d'exploration web baptisé **Sisyphe** (ou **RawBrowser**), qui évoluera ensuite vers **NotGoogle**, un navigateur rendant hommage au web des années 90. Tu vas progresser par paliers :
1. **Palier 1** : Un script minimaliste en ligne de commande pour manipuler les rouages réseau de base (Sockets & HTTP).
2. **Palier 2** : Une version graphique (`Tkinter`) pour matérialiser le concept de fenêtre, de barre d'adresse et de rendu passif.
3. **Palier 3** : Une version robuste capable de naviguer de manière sécurisée (TLS/SSL) sur le vrai Internet moderne.
4. **Palier 4** : Le suivi automatique et la gestion des redirections HTTP (301 et 302).
5. **Palier 5** : La purification sémantique du rendu en filtrant le contenu des scripts et styles.
6. **Palier 6** : La simulation d'un moteur de Layout et de Painting avec des styles dynamiques (Tkinter Tags).
7. **Palier 7** : Vers le Web Rétro des Années 90 avec support du centrage et des formulaires interactifs (`notgoogle_v1.py`).

À la fin de ce TP, tu auras compris concrètement :
* **Couche Transport** : Comment ouvrir et gérer un socket TCP.
* **Couche Application** : Comment formuler une véritable requête HTTP/1.1 à la main.
* **Sécurité** : Comment négocier un chiffrement SSL/TLS.
* **Moteur de Rendu** : Comment parser passivement du HTML pour l'afficher à l'écran.
* **Moteur de Peinture (Painting)** : Comment injecter dynamiquement des widgets interactifs natifs dans une page web interprétée.

---

## 🛠️ Prérequis & Outillage

* **Python 3.x** installé sur ta machine (Vérifie avec `python3 --version`).
* **Zéro dépendance externe** : Nous utiliserons uniquement les bibliothèques standards fournies avec Python (`socket`, `ssl`, `urllib`, `tkinter`).
* Un éditeur de code (VS Code, Cursor, Vim, etc.).

---

## 🧩 PALIER 1 : L'Architecture Réseau de Bas Niveau (Mode Terminal)

L'objectif de ce premier jalon est de créer un script qui communique uniquement via le terminal. Nous allons écrire nous-mêmes notre requête HTTP.

### Étape 1.1 : L'analyseur d'intention (Saisie)

Crée un fichier nommé `rawbrowser_term.py`. Un navigateur doit analyser ce que saisit l'utilisateur pour faire la différence entre une **adresse directe** (ex: `wikipedia.org`) et une **recherche** par mots-clés (ex: `protocole routing`).

Ajoute la fonction d'analyse dans ton fichier :

```python
import socket        # Accès aux sockets réseau de bas niveau (TCP/IP)
import urllib.parse  # Encodage des caractères spéciaux dans les URLs (%20, etc.)

def analyser_saisie(saisie):
    """
    Détermine si l'utilisateur veut aller sur un site directement
    ou lancer une recherche par mots-clés.
    Renvoie un tuple : (type_action, hote, port, chemin)
    """
    saisie = saisie.strip()
    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov"]
    
    # On considère que c'est un site direct s'il y a une extension et aucun espace
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        print(f"[#] Adresse directe détectée : {saisie}")
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 80, chemin
    else:
        print(f"[#] Mots-clés détectés. Recherche pour : '{saisie}'")
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        # On utilise l'interface HTML épurée de DuckDuckGo (idéale à parser)
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 80, chemin
```

### Étape 1.2 : Le Socket et l'envoi de la trame HTTP

Un navigateur n'utilise pas de fonctions magiques tout de suite. Au plus bas niveau, il ouvre un socket réseau standard TCP.

Ajoute la fonction réseau et la séparation des en-têtes :

```python
def recuperer_page(hote, port, chemin):
    """Ouvre un socket TCP et injecte une requête HTTP en texte brut (Port 80)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5.0)
        s.connect((hote, port))

        # Construction manuelle de la trame HTTP/1.1 (Couche Application)
        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: MiniNavigateurTerminal/1.0\r\n"
            f"Connection: close\r\n\r\n"
        )
        s.send(requete.encode('utf-8'))

        # Réception du flux de données par tampons (buffers)
        reponse = b""
        while True:
            morceau = s.recv(4096)
            if not morceau:
                break
            reponse += morceau

        s.close()
        return reponse.decode('utf-8', errors='ignore')
    except Exception as e:
        return f"Erreur de connexion : {e}"

def separer_http(reponse_complete):
    """Sépare les en-têtes HTTP de la charge utile (corps HTML)."""
    if "\r\n\r\n" in reponse_complete:
        entetes, corps_html = reponse_complete.split("\r\n\r\n", 1)
        return entetes, corps_html
    return "Pas d'en-têtes valides", reponse_complete
```

> [!NOTE]
> **Note R&T** : Le double retour à la ligne `\r\n\r\n` est la frontière normalisée par la RFC du protocole HTTP pour indiquer la fin des métadonnées de l'en-tête et le début du code de la page (corps).

### Étape 1.3 : Le Moteur de Rendu textuel

Le code HTML reçu est une forêt de balises complexes. Notre moteur va analyser la chaîne de caractères caractère par caractère, masquer les balises `<...>` et styliser le texte avec des codes couleurs ANSI.

```python
def moteur_de_rendu(html, type_action):
    rendu = ""
    dans_balise = False
    balise_courante = ""

    i = 0
    while i < len(html):
        char = html[i]
        if char == "<":
            dans_balise = True
            balise_courante = ""
        elif char == ">":
            dans_balise = False
            # Interprétation de la mise en page lors de la fermeture d'une balise
            if balise_courante.startswith("p") or balise_courante == "/p" or balise_courante.startswith("tr"):
                rendu += "\n"
            elif balise_courante.startswith("h1") or balise_courante.startswith("h2") or balise_courante.startswith("h3"):
                rendu += "\n\033[1;31m[TITRE] " # Écriture en Rouge et Gras dans le terminal
            elif balise_courante in ["/h1", "/h2", "/h3"]:
                rendu += "\033[0m\n" # Réinitialisation des couleurs

            # Repérage des classes CSS de liens de résultats DuckDuckGo
            if 'class="result__url"' in balise_courante:
                rendu += "\n\033[1;34m[LIEN TROUVÉ] \033[0m"
        elif dans_balise:
            balise_courante += char
        else:
            if char not in ['\t', '\r']:
                rendu += char
        i += 1

    lignes = [ligne.strip() for ligne in rendu.split("\n") if ligne.strip()]
    return "\n".join(lignes)
```

### Étape 1.4 : La Boucle principale

Ajoute enfin le bloc de contrôle principal et la fonction `executer_navigateur` pour pouvoir interagir directement dans ton terminal !

```python
def executer_navigateur():
    print("==================================================")
    print("      MINI-NAVIGATEUR R&T — VERSION TERMINAL      ")
    print("==================================================")
    
    while True:
        saisie = input("\n> Entrez une adresse ou des mots-clés : ")
        if saisie.lower() == "quitter":
            break
        if not saisie:
            continue

        action, hote, port, chemin = analyser_saisie(saisie)
        print(f"[*] Envoi de la requête HTTP vers {hote}...")
        reponse_brute = recuperer_page(hote, port, chemin)
        entetes, html_pur = separer_http(reponse_brute)

        print("\n" + "=" * 20 + " RENDU INTERPRÉTÉ " + "=" * 20)
        print(moteur_de_rendu(html_pur, action))
        print("=" * 52)

if __name__ == "__main__":
    executer_navigateur()
```

Lance ton script `rawbrowser_term.py` dans ton terminal ! Tu peux dès à présent tester des recherches textuelles de base.

---

## 🖥️ PALIER 2 : Matérialiser l'Application (L'Interface Graphique)

Travailler dans le terminal a ses limites. Pour rendre le concept de navigateur plus tangible, nous allons basculer sur une architecture événementielle en créant une vraie fenêtre de bureau avec une barre d'adresse et une zone d'affichage.

### Étape 2.1 : Comprendre Tkinter et les évènements

En mode graphique, on n'utilise plus de boucle infinie `while True` classique. C'est la fenêtre graphique qui tourne en tâche de fond (`mainloop()`) et attend que l'utilisateur clique sur un bouton ou appuie sur la touche Entrée.

Crée un fichier nommé `rawbrowser_window.py`. Tu conserves tes fonctions `analyser_saisie`, `recuperer_page` et `separer_http` (avec le port 80). Nous allons introduire un moteur de rendu adapté à l'interface Tkinter (les codes couleurs ANSI `\033` du terminal ne fonctionnent pas ici) et la classe graphique principale.

Ajoute le code suivant dans `rawbrowser_window.py` :

```python
import socket
import urllib.parse
import tkinter as tk
from tkinter import messagebox, scrolledtext

# (Tu conserves tes fonctions analyser_saisie, recuperer_page et separer_http du Palier 1)

def moteur_de_rendu_graphique(html, type_action):
    """Moteur adapté à Tkinter (Les codes couleur ANSI \033 du terminal ne fonctionnent pas ici)."""
    rendu = ""
    dans_balise = False
    balise_courante = ""
    
    i = 0
    while i < len(html):
        char = html[i]
        if char == "<":
            dans_balise = True
            balise_courante = ""
        elif char == ">":
            dans_balise = False
            if balise_courante.startswith("p") or balise_courante == "/p" or balise_courante.startswith("tr"):
                rendu += "\n"
            elif balise_courante.startswith("h1") or balise_courante.startswith("h2"):
                rendu += "\n\n[TITRE] "
            elif balise_courante in ["/h1", "/h2"]:
                rendu += "\n"
                
            if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                rendu += "\n\n✨ [RÉSULTAT] : "
        elif dans_balise:
            balise_courante += char
        else:
            if char not in ['\t', '\r']:
                rendu += char
        i += 1
        
    lignes = [ligne.strip() for ligne in rendu.split("\n") if ligne.strip()]
    return "\n\n".join(lignes)

class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("Sisyphe — Mini-Navigateur Visuel")
        self.root.geometry("900x600")
        self.root.configure(bg="#1e1e1e") # Thème sombre épuré

        # Barre d'outils supérieure
        self.barre_outils = tk.Frame(root, bg="#2d2d2d", padx=10, pady=10)
        self.barre_outils.pack(fill=tk.X)

        self.label_url = tk.Label(self.barre_outils, text="🌐 URL / Recherche :", bg="#2d2d2d", fg="#ffffff", font=("Helvetica", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(0, 10))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#1e1e1e", fg="#ffffff", insertbackground="white", font=("Helvetica", 11), bd=0, highlightthickness=1, highlightbackground="#555555")
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, ipady=4)
        self.barre_adresse.insert(0, "wikipedia.org") 
        self.barre_adresse.bind("<Return>", lambda event: self.charger_page()) # Touche Entrée

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=self.charger_page, bg="#007aff", fg="#ffffff", bd=0, font=("Helvetica", 10, "bold"), padx=15, pady=3)
        self.bouton_aller.pack(side=tk.LEFT, padx=(10, 0))

        # Zone de texte défilante pour le rendu HTML
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Courier New", 11), wrap=tk.WORD, bd=0, padx=15, pady=15)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        self.zone_affichage.insert(tk.END, "Entrez une saisie pour commencer...")

    def charger_page(self):
        saisie = self.barre_adresse.get()
        if not saisie: return

        self.zone_affichage.delete('1.0', tk.END)
        self.zone_affichage.insert(tk.END, f"[*] Connexion HTTP lancée vers : {saisie}...\n")
        self.root.update() 

        action, hote, port, chemin = analyser_saisie(saisie)
        reponse_brute = recuperer_page(hote, port, chemin)
        
        if "Erreur de connexion" in reponse_brute:
            messagebox.showerror("Erreur Réseau", reponse_brute)
            return

        entetes, html_pur = separer_http(reponse_brute)
        self.zone_affichage.delete('1.0', tk.END)
        self.zone_affichage.insert(tk.END, moteur_de_rendu_graphique(html_pur, action))

if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
```

---

## 🌍 PALIER 3 : Le Véritable Navigateur Robuste (Passage au HTTPS Sécurisé)

Si tu as testé le Palier 2 sur le vrai Internet, tu as dû remarquer un problème majeur : la plupart des requêtes directes échouent ou affichent une page vide. Pourquoi ? Parce que le web moderne refuse les connexions non chiffrées sur le port 80. Les serveurs imposent le HTTPS (Port 443).

Nous allons mettre à niveau notre code pour intégrer une couche cryptographique TLS de manière robuste.

> [!WARNING]
> **Le Web Moderne impose le HTTPS** : Le protocole HTTP brut (port 80) est obsolète pour la navigation publique. Sans chiffrement SSL/TLS (port 443), la majorité des sites Web de confiance refuseront de répondre ou renverront des erreurs de redirection.

### Étape 3.1 : Modifier l'analyseur pour imposer le Port 443

Modifie ta fonction `analyser_saisie(saisie)` pour intercepter et nettoyer les éventuels préfixes `http://` ou `https://` saisis par habitude, et forcer le port d'écoute à `443` :

```python
def analyser_saisie(saisie):
    saisie = saisie.strip()
    saisie = saisie.replace("http://", "").replace("https://", "") # Nettoyage

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 443, chemin # Changement de port vers le HTTPS
    else:
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 443, chemin # DuckDuckGo HTML impose lui aussi le 443
```

### Étape 3.2 : Implémenter le wrapper SSL/TLS sur le Socket

Nous allons importer le module `ssl` de Python. Si la fonction détecte une connexion sur le port 443, elle va encapsuler (envelopper) notre socket TCP classique dans une couche de chiffrement.

Modifie ta fonction `recuperer_page` ainsi :

```python
import ssl # Gère le chiffrement de sécurité HTTPS

def recuperer_page(hote, port, chemin):
    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(5.0)

        # Si port 443 : On active la sécurisation TLS
        if port == 443:
            contexte_ssl = ssl.create_default_context()
            # Les lignes ci-dessous évitent les rejets de certificats sur les proxies d'IUT
            contexte_ssl.check_hostname = False
            contexte_ssl.verify_mode = ssl.CERT_NONE
            
            # On enveloppe le socket TCP standard
            s = contexte_ssl.wrap_socket(sock_standard, server_hostname=hote)
        else:
            s = sock_standard

        s.connect((hote, port))

        # Envoi de la requête avec un User-Agent de navigateur moderne pour éviter les blocages anti-bots
        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) MiniNavigatorRT/3.0\r\n"
            f"Connection: close\r\n\r\n"
        )
        s.send(requete.encode('utf-8'))

        reponse = b""
        while True:
            morceau = s.recv(4096)
            if not morceau:
                break
            reponse += morceau

        s.close()
        # errors='ignore' évite les crashs si des caractères ou émojis complexes sont reçus
        return reponse.decode('utf-8', errors='ignore')
        
    except Exception as e:
        return f"Erreur de connexion : {e}"
```

> [!TIP]
> **Pourquoi `check_hostname = False` et `verify_mode = ssl.CERT_NONE` ?**
> Dans le cadre d'un réseau pédagogique (comme à l'IUT), les flux SSL/TLS peuvent être interceptés ou faire l'objet de certificats auto-signés. Désactiver la vérification stricte évite de bloquer la navigation de l'étudiant, tout en conservant le mécanisme d'encapsulation réseau TLS.

### Étape 3.3 : Code complet du Navigateur Sécurisé (v3)

Crée un fichier nommé `rawbrowser_v3.py` et assemble l'ensemble de notre code final. C'est ce script qui servira de référence fonctionnelle complète.

```python
import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox, scrolledtext

def analyser_saisie(saisie):
    """
    Analyse intelligente : nettoie les protocoles et force la bascule
    sur le port sécurisé 443 (HTTPS) pour le web moderne.
    """
    saisie = saisie.strip()
    saisie = saisie.replace("http://", "").replace("https://", "")

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        print(f"[#] Extraction adresse directe : {saisie}")
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 443, chemin
    else:
        print(f"[#] Préparation de la requête de recherche : '{saisie}'")
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 443, chemin

def recuperer_page(hote, port, chemin):
    """Se connecte de manière robuste en enveloppant le socket avec TLS."""
    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(5.0)

        if port == 443:
            contexte_ssl = ssl.create_default_context()
            contexte_ssl.check_hostname = False
            contexte_ssl.verify_mode = ssl.CERT_NONE
            s = contexte_ssl.wrap_socket(sock_standard, server_hostname=hote)
        else:
            s = sock_standard

        s.connect((hote, port))

        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) MiniNavigatorRT/3.0\r\n"
            f"Connection: close\r\n\r\n"
        )
        s.send(requete.encode('utf-8'))

        reponse = b""
        while True:
            morceau = s.recv(4096)
            if not morceau:
                break
            reponse += morceau

        s.close()
        return reponse.decode('utf-8', errors='ignore')
    except Exception as e:
        return f"Erreur de connexion : {e}"

def separer_http(reponse_complete):
    if "\r\n\r\n" in reponse_complete:
        return reponse_complete.split("\r\n\r\n", 1)
    return "Pas d'en-têtes valides", reponse_complete

def moteur_de_rendu_graphique(html, type_action):
    rendu = ""
    dans_balise = False
    balise_courante = ""
    
    i = 0
    while i < len(html):
        char = html[i]
        if char == "<":
            dans_balise = True
            balise_courante = ""
        elif char == ">":
            dans_balise = False
            if balise_courante.startswith("p") or balise_courante == "/p" or balise_courante.startswith("tr"):
                rendu += "\n"
            elif balise_courante.startswith("h1") or balise_courante.startswith("h2") or balise_courante.startswith("h3"):
                rendu += "\n\n[TITRE] "
            elif balise_courante in ["/h1", "/h2", "/h3"]:
                rendu += "\n"
                
            if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                rendu += "\n\n✨ [LIEN RÉSULTAT] : "
        elif dans_balise:
            balise_courante += char
        else:
            if char not in ['\t', '\r']:
                rendu += char
        i += 1
        
    lignes = [ligne.strip() for ligne in rendu.split("\n") if ligne.strip()]
    return "\n\n".join(lignes)

class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("Sisyphe — Le Navigateur R&T")
        self.root.geometry("950x650")
        self.root.configure(bg="#1e1e1e")

        self.barre_outils = tk.Frame(root, bg="#2d2d2d", padx=10, pady=10)
        self.barre_outils.pack(fill=tk.X)

        self.label_url = tk.Label(self.barre_outils, text="🌐 Recherche / URL :", bg="#2d2d2d", fg="#ffffff", font=("Helvetica", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(0, 10))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#1e1e1e", fg="#ffffff", insertbackground="white", font=("Helvetica", 11), bd=0, highlightthickness=1, highlightbackground="#555555")
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, ipady=4)
        self.barre_adresse.insert(0, "wikipedia.org") 
        self.barre_adresse.bind("<Return>", lambda event: self.charger_page())

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=self.charger_page, bg="#007aff", fg="#ffffff", activebackground="#0056b3", activeforeground="#ffffff", font=("Helvetica", 10, "bold"), bd=0, padx=15, pady=3)
        self.bouton_aller.pack(side=tk.LEFT, padx=(10, 0))

        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Courier New", 11), wrap=tk.WORD, bd=0, padx=15, pady=15)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        self.zone_affichage.insert(tk.END, "Tapez un mot-clé ou une adresse web directe...")

    def charger_page(self):
        saisie = self.barre_adresse.get()
        if not saisie: return

        self.zone_affichage.delete('1.0', tk.END)
        self.zone_affichage.insert(tk.END, f"[*] Établissement de la liaison sécurisée pour : {saisie}...\n")
        self.root.update() 

        action, hote, port, chemin = analyser_saisie(saisie)
        reponse_brute = recuperer_page(hote, port, chemin)
        
        if "Erreur de connexion" in reponse_brute:
            messagebox.showerror("Erreur Réseau Securisée", reponse_brute)
            self.zone_affichage.delete('1.0', tk.END)
            return

        entetes, html_pur = separer_http(reponse_brute)
        page_a_l_ecran = moteur_de_rendu_graphique(html_pur, action)

        self.zone_affichage.delete('1.0', tk.END)
        
        recap = f"[INTENTION: {action} | COUCHE TRANSPORT: TCP + TLS | PORT ACCÈS: {port}]\n"
        recap += "="*75 + "\n\n"
        
        self.zone_affichage.insert(tk.END, recap + page_a_l_ecran)

if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
```

Tu as développé un véritable navigateur web fonctionnel et autonome, capable d'interroger le vrai web mondial de manière sécurisée en combinant programmation et protocoles de routage applicatif !

---

## 🚀 PALIER 4 : Gérer les Redirections HTTP (Vers la version 5)

Si tu as testé le Palier 3 sur Wikipédia en tapant simplement `wikipedia.org`, tu as dû faire face à une surprise pédagogique classique : une page presque vide affichant l'avis **"301 Moved Permanently"**. 

### 🔍 Le Piège des Redirections HTTP

Pourquoi ce message ? Les serveurs web modernes refusent de servir le contenu sans connaître la localisation ou la langue souhaitée. En tapant `wikipedia.org` dans un navigateur commercial, celui-ci reçoit un code statut HTTP `301` ou `302` avec l'en-tête `Location: https://www.wikipedia.org/` ou `https://fr.wikipedia.org/`, et s'y connecte de manière invisible pour l'utilisateur.

Pour transformer notre application en un véritable navigateur autonome, nous devons automatiser ce suivi de déménagement.

### Étape 4.1 : Automatiser le suivi des redirections dans `charger_page`

Dans notre classe `FenetreNavigateur`, nous allons implémenter une boucle de redirection dans la méthode `charger_page`. Si les en-têtes HTTP de la réponse contiennent le code statut `301` ou `302`, nous allons extraire l'adresse cible située dans l'en-tête `Location:`, ré-analyser l'URL et relancer la requête socket de manière transparente.

> [!IMPORTANT]
> **Éviter les boucles infinies** : Pour éviter qu'une mauvaise configuration serveur ou un cycle de redirection ne fasse planter notre programme, nous allons fixer une limite stricte (par exemple, un maximum de 5 redirections successives).

Voici le code complet du script `rawbrowser_v5.py` incluant ce comportement :

```python
import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox, scrolledtext

def analyser_saisie(saisie):
    """
    Analyse intelligente : nettoie les protocoles et force la bascule
    sur le port sécurisé 443 (HTTPS) pour le web moderne.
    """
    saisie = saisie.strip()
    
    # Nettoyage automatique si l'utilisateur saisit le protocole complet
    saisie = saisie.replace("http://", "").replace("https://", "")

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        print(f"[#] Extraction adresse directe : {saisie}")
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 443, chemin
    else:
        print(f"[#] Préparation de la requête de recherche : '{saisie}'")
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 443, chemin

def recuperer_page(hote, port, chemin):
    """Se connecte de manière robuste en enveloppant le socket avec TLS."""
    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(5.0)

        # Implémentation de la couche SSL/TLS pour le port 443
        if port == 443:
            contexte_ssl = ssl.create_default_context()
            # Tolérance aux pare-feu d'établissements/IUT qui modifient les certificats
            contexte_ssl.check_hostname = False
            contexte_ssl.verify_mode = ssl.CERT_NONE
            
            s = contexte_ssl.wrap_socket(sock_standard, server_hostname=hote)
        else:
            s = sock_standard

        s.connect((hote, port))

        # Envoi de la requête HTTP/1.1 avec en-têtes réalistes (évite les blocages anti-bots)
        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) MiniNavigatorRT/3.0\r\n"
            f"Connection: close\r\n\r\n"
        )
        s.send(requete.encode('utf-8'))

        reponse = b""
        while True:
            morceau = s.recv(4096)
            if not morceau:
                break
            reponse += morceau

        s.close()
        # 'ignore' protège des crashs d'encodage sur les symboles ou emojis complexes
        return reponse.decode('utf-8', errors='ignore')
        
    except Exception as e:
        return f"Erreur de connexion : {e}"

def separer_http(reponse_complete):
    if "\r\n\r\n" in reponse_complete:
        return reponse_complete.split("\r\n\r\n", 1)
    return "Pas d'en-têtes valides", reponse_complete

def moteur_de_rendu_graphique(html, type_action):
    """Moteur adapté à Tkinter."""
    rendu = ""
    dans_balise = False
    balise_courante = ""
    
    i = 0
    while i < len(html):
        char = html[i]
        if char == "<":
            dans_balise = True
            balise_courante = ""
        elif char == ">":
            dans_balise = False
            if balise_courante.startswith("p") or balise_courante == "/p" or balise_courante.startswith("tr"):
                rendu += "\n"
            elif balise_courante.startswith("h1") or balise_courante.startswith("h2") or balise_courante.startswith("h3"):
                rendu += "\n\n[TITRE] "
            elif balise_courante in ["/h1", "/h2", "/h3"]:
                rendu += "\n"
                
            if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                rendu += "\n\n✨ [LIEN RÉSULTAT] : "
        elif dans_balise:
            balise_courante += char
        else:
            if char not in ['\t', '\r']:
                rendu += char
        i += 1
        
    lignes = [ligne.strip() for ligne in rendu.split("\n") if ligne.strip()]
    return "\n\n".join(lignes)

class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("Sisyphe — Le Navigateur R&T")
        self.root.geometry("950x650")
        self.root.configure(bg="#1e1e1e")

        # Barre de navigation
        self.barre_outils = tk.Frame(root, bg="#2d2d2d", padx=10, pady=10)
        self.barre_outils.pack(fill=tk.X)

        self.label_url = tk.Label(self.barre_outils, text="🌐 Recherche / URL :", bg="#2d2d2d", fg="#ffffff", font=("Helvetica", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(0, 10))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#1e1e1e", fg="#ffffff", insertbackground="white", font=("Helvetica", 11), bd=0, highlightthickness=1, highlightbackground="#555555")
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, ipady=4)
        self.barre_adresse.insert(0, "wikipedia.org") 
        self.barre_adresse.bind("<Return>", lambda event: self.charger_page())

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=self.charger_page, bg="#007aff", fg="#ffffff", activebackground="#0056b3", activeforeground="#ffffff", font=("Helvetica", 10, "bold"), bd=0, padx=15, pady=3)
        self.bouton_aller.pack(side=tk.LEFT, padx=(10, 0))

        # Écran d'affichage
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Courier New", 11), wrap=tk.WORD, bd=0, padx=15, pady=15)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        self.zone_affichage.insert(tk.END, "Tapez un mot-clé ou une adresse web directe...")

    def charger_page(self):
        saisie = self.barre_adresse.get()
        if not saisie: return

        self.zone_affichage.delete('1.0', tk.END)
        self.zone_affichage.insert(tk.END, f"[*] Établissement de la liaison sécurisée pour : {saisie}...\n")
        self.root.update() 

        action, hote, port, chemin = analyser_saisie(saisie)
        
        # On lance une boucle pour suivre les redirections (max 5 pour éviter les boucles infinies)
        redirections_max = 5
        while redirections_max > 0:
            reponse_brute = recuperer_page(hote, port, chemin)
            
            if "Erreur de connexion" in reponse_brute:
                messagebox.showerror("Erreur Réseau Sécurisée", reponse_brute)
                self.zone_affichage.delete('1.0', tk.END)
                return

            entetes, html_pur = separer_http(reponse_brute)
            
            # --- LOGIQUE DE REDIRECTION ---
            # On cherche si le serveur nous dit "301" ou "302" dans la première ligne des en-têtes
            premiere_ligne = entetes.split("\r\n")[0]
            if "301" in premiere_ligne or "302" in premiere_ligne:
                # On cherche la ligne "Location:" dans les en-têtes pour savoir où aller
                nouvelle_url = ""
                for ligne in entetes.split("\r\n"):
                    if ligne.lower().startswith("location:"):
                        nouvelle_url = ligne.split(":", 1)[1].strip()
                        break
                
                if nouvelle_url:
                    print(f"[➔] Redirection détectée vers : {nouvelle_url}")
                    # On ré-analyse la nouvelle URL pour le prochain tour de boucle
                    action, hote, port, chemin = analyser_saisie(nouvelle_url)
                    redirections_max -= 1
                    continue # On recommence la boucle while avec la nouvelle URL !
            
            # Si ce n'est pas une redirection, on sort de la boucle pour afficher la page
            break

        page_a_l_ecran = moteur_de_rendu_graphique(html_pur, action)
        self.zone_affichage.delete('1.0', tk.END)
        
        recap = f"[INTENTION: {action} | COUCHE TRANSPORT: TCP + TLS | PORT ACCÈS: {port}]\n"
        recap += "="*75 + "\n\n"
        
        self.zone_affichage.insert(tk.END, recap + page_a_l_ecran)

if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
```

---

## 🧹 PALIER 5 : Purifier le Rendu (Vers la version 6)

Maintenant que nous suivons les redirections, tente de charger Wikipédia. Tu vas observer un autre phénomène gênant : la zone d'affichage est polluée par des centaines de lignes de design CSS brut (du type `.sprite{background-image:...`, `.svg-Commons-logo_sister{...`).

### 🔍 Le Piège des Balises de Code Interne (`<style>` et `<script>`)

Notre parser naïf enlève correctement les balises HTML situées entre `<` et `>`, mais il conserve et affiche bêtement le texte brut situé *entre* l'ouverture et la fermeture de blocs non sémantiques comme `<style>...</style>` (feuilles de style CSS intégrées) ou `<script>...</script>` (scripts JavaScript intégrés).

Pour obtenir une page lisible et épurée, notre moteur de rendu doit apprendre à ignorer complètement tout le texte situé à l'intérieur de ces balises invisibles.

### Étape 5.1 : Ignorer le contenu invisible dans le Parser

Nous allons modifier notre fonction `moteur_de_rendu_graphique` en introduisant des indicateurs (*flags*) d'état. Dès que notre parser d'état détecte une balise `<script>` ou `<style>`, il lève le drapeau `ignorer_contenu` et passe tous les caractères suivants sous silence, jusqu'à ce qu'il croise la balise de fermeture correspondante `</script>` ou `</style>`.

Voici le script complet `rawbrowser_v6.py` purifié de ces scories :

```python
import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox, scrolledtext

def analyser_saisie(saisie):
    """
    Analyse intelligente : nettoie les protocoles et force la bascule
    sur le port sécurisé 443 (HTTPS) pour le web moderne.
    """
    saisie = saisie.strip()
    saisie = saisie.replace("http://", "").replace("https://", "")

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        print(f"[#] Extraction adresse directe : {saisie}")
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 443, chemin
    else:
        print(f"[#] Préparation de la requête de recherche : '{saisie}'")
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 443, chemin

def recuperer_page(hote, port, chemin):
    """Se connecte de manière robuste en enveloppant le socket avec TLS."""
    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(5.0)

        if port == 443:
            contexte_ssl = ssl.create_default_context()
            contexte_ssl.check_hostname = False
            contexte_ssl.verify_mode = ssl.CERT_NONE
            s = contexte_ssl.wrap_socket(sock_standard, server_hostname=hote)
        else:
            s = sock_standard

        s.connect((hote, port))

        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) MiniNavigatorRT/3.0\r\n"
            f"Connection: close\r\n\r\n"
        )
        s.send(requete.encode('utf-8'))

        reponse = b""
        while True:
            morceau = s.recv(4096)
            if not morceau:
                break
            reponse += morceau

        s.close()
        return reponse.decode('utf-8', errors='ignore')
    except Exception as e:
        return f"Erreur de connexion : {e}"

def separer_http(reponse_complete):
    if "\r\n\r\n" in reponse_complete:
        return reponse_complete.split("\r\n\r\n", 1)
    return "Pas d'en-têtes valides", reponse_complete

def moteur_de_rendu_graphique(html, type_action):
    """
    Analyse le code HTML brut caractère par caractère.
    Ignore intelligemment TOUT le contenu des blocs <script> et <style>
    pour éviter d'afficher du code brut à l'écran.
    """
    rendu = ""
    dans_balise = False
    balise_courante = ""
    
    # Flags pour ignorer le contenu des scripts et styles
    ignorer_contenu = False
    bloc_a_ignorer = "" # Peut être "script" ou "style"
    
    i = 0
    while i < len(html):
        char = html[i]
        
        if char == "<":
            dans_balise = True
            balise_courante = ""
            
        elif char == ">":
            dans_balise = False
            balise_nettoyee = balise_courante.lower().strip()
            
            # 1. Détection de l'entrée dans un bloc invisible
            if balise_nettoyee.startswith("script") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "script"
            elif balise_nettoyee.startswith("style") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "style"
                
            # 2. Détection de la sortie d'un bloc invisible
            elif balise_nettoyee == f"/{bloc_a_ignorer}" and ignorer_contenu:
                ignorer_contenu = False
                bloc_a_ignorer = ""
                i += 1
                continue
            
            # 3. Formater la mise en page uniquement si on n'est pas dans un bloc ignoré
            if not ignorer_contenu:
                if balise_nettoyee.startswith("p") or balise_nettoyee == "/p" or balise_nettoyee.startswith("tr"):
                    rendu += "\n"
                elif balise_nettoyee.startswith("h1") or balise_nettoyee.startswith("h2") or balise_nettoyee.startswith("h3"):
                    rendu += "\n\n[TITRE] "
                elif balise_nettoyee in ["/h1", "/h2", "/h3"]:
                    rendu += "\n"
                    
                if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                    rendu += "\n\n✨ [LIEN RÉSULTAT] : "
                    
        elif dans_balise:
            balise_courante += char
        else:
            # On ajoute le texte uniquement si on n'est pas au milieu d'un script ou d'un style !
            if not ignorer_contenu:
                if char not in ['\t', '\r']:
                    rendu += char
        i += 1
        
    lignes = [ligne.strip() for ligne in rendu.split("\n") if ligne.strip()]
    return "\n\n".join(lignes)

class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("Sisyphe — Le Navigateur R&T")
        self.root.geometry("950x650")
        self.root.configure(bg="#1e1e1e")

        # Barre de navigation
        self.barre_outils = tk.Frame(root, bg="#2d2d2d", padx=10, pady=10)
        self.barre_outils.pack(fill=tk.X)

        self.label_url = tk.Label(self.barre_outils, text="🌐 Recherche / URL :", bg="#2d2d2d", fg="#ffffff", font=("Helvetica", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(0, 10))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#1e1e1e", fg="#ffffff", insertbackground="white", font=("Helvetica", 11), bd=0, highlightthickness=1, highlightbackground="#555555")
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, ipady=4)
        self.barre_adresse.insert(0, "wikipedia.org") 
        self.barre_adresse.bind("<Return>", lambda event: self.charger_page())

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=self.charger_page, bg="#007aff", fg="#ffffff", activebackground="#0056b3", activeforeground="#ffffff", font=("Helvetica", 10, "bold"), bd=0, padx=15, pady=3)
        self.bouton_aller.pack(side=tk.LEFT, padx=(10, 0))

        # Écran d'affichage
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Courier New", 11), wrap=tk.WORD, bd=0, padx=15, pady=15)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        self.zone_affichage.insert(tk.END, "Tapez un mot-clé ou une adresse web directe...")

    def charger_page(self):
        saisie = self.barre_adresse.get()
        if not saisie: return

        self.zone_affichage.delete('1.0', tk.END)
        self.zone_affichage.insert(tk.END, f"[*] Établissement de la liaison sécurisée pour : {saisie}...\n")
        self.root.update() 

        action, hote, port, chemin = analyser_saisie(saisie)
        
        # On lance une boucle pour suivre les redirections (max 5 pour éviter les boucles infinies)
        redirections_max = 5
        while redirections_max > 0:
            reponse_brute = recuperer_page(hote, port, chemin)
            
            if "Erreur de connexion" in reponse_brute:
                messagebox.showerror("Erreur Résecure", reponse_brute)
                self.zone_affichage.delete('1.0', tk.END)
                return

            entetes, html_pur = separer_http(reponse_brute)
            
            # --- LOGIQUE DE REDIRECTION ---
            # On cherche si le serveur nous dit "301" ou "302" dans la première ligne des en-têtes
            premiere_ligne = entetes.split("\r\n")[0]
            if "301" in premiere_ligne or "302" in premiere_ligne:
                # On cherche la ligne "Location:" dans les en-têtes pour savoir où aller
                nouvelle_url = ""
                for ligne in entetes.split("\r\n"):
                    if ligne.lower().startswith("location:"):
                        nouvelle_url = ligne.split(":", 1)[1].strip()
                        break
                
                if nouvelle_url:
                    print(f"[➔] Redirection détectée vers : {nouvelle_url}")
                    # On ré-analyse la nouvelle URL pour le prochain tour de boucle
                    action, hote, port, chemin = analyser_saisie(nouvelle_url)
                    redirections_max -= 1
                    continue # On recommence la boucle while avec la nouvelle URL !
            
            # Si ce n'est pas une redirection, on sort de la boucle pour afficher la page
            break

        page_a_l_ecran = moteur_de_rendu_graphique(html_pur, action)
        self.zone_affichage.delete('1.0', tk.END)
        
        recap = f"[INTENTION: {action} | COUCHE TRANSPORT: TCP + TLS | PORT ACCÈS: {port}]\n"
        recap += "="*75 + "\n\n"
        
        self.zone_affichage.insert(tk.END, recap + page_a_l_ecran)

if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
```

C'est exactement ainsi que les vrais moteurs de rendu construisent leur arbre d'affichage (le *Render Tree*) en éludant tout contenu non sémantique.

---

## 🎨 PALIER 6 : Moteur de Layout et Painting Graphique (Vers la version 7)

Nous disposons à présent d'un moteur de rendu qui isole parfaitement le texte. Néanmoins, l'affichage reste uniforme et monochrome. S'attaquer à l'interprétation des styles, c'est entrer dans le coeur fonctionnel d'un vrai navigateur (les phases de **Layout/Reflow** et de **Painting**).

### 📋 Comment un vrai navigateur gère-t-il le CSS ?

Dans un projet industriel, le navigateur construit le **CSSOM** (*CSS Object Model*), un arbre logique représentant les styles. Il croise ensuite le DOM (structure HTML) et le CSSOM pour appliquer le design.

Pour notre TP, nous allons simuler un système de CSS interne simplifié : notre parser va identifier les propriétés de base des balises sémantiques et utiliser les **Tags de Tkinter** pour styliser dynamiquement et élégamment la zone d'affichage textuelle.

### Étape 6.1 : Mettre à jour le Parseur pour associer des Styles

Pour appliquer du style sur Tkinter, nous ne pouvons pas lui injecter une chaîne brute. Notre fonction `moteur_de_rendu_graphique` doit renvoyer une liste de tuples contenant du texte et son identifiant de style associé `(texte_a_afficher, style)`.

Met à jour ta fonction réseau de rendu dans le script final :

```python
def moteur_de_rendu_graphique(html, type_action):
    """
    Analyse le HTML et extrait des blocs de texte associés à des styles.
    Gère l'alignement et les couleurs basiques (simulation CSS/HTML).
    """
    # Liste de tuples : (texte_a_afficher, nom_du_tag_style)
    elements_rendus = []
    
    dans_balise = False
    balise_courante = ""
    ignorer_contenu = False
    bloc_a_ignorer = ""
    
    # Style par défaut appliqué au bloc courant
    style_courant = "normal"
    
    i = 0
    while i < len(html):
        char = html[i]
        
        if char == "<":
            dans_balise = True
            balise_courante = ""
            
        elif char == ">":
            dans_balise = False
            balise_nettoyee = balise_courante.lower().strip()
            
            # Gestion des blocs à ignorer (Scripts et Styles CSS natifs)
            if balise_nettoyee.startswith("script") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "script"
            elif balise_nettoyee.startswith("style") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "style"
            elif balise_nettoyee == f"/{bloc_a_ignorer}" and ignorer_contenu:
                ignorer_contenu = False
                bloc_a_ignorer = ""
                i += 1
                continue
            
            # Changement de style en fonction des balises lues (Simulation Layout/CSS Tree)
            if not ignorer_contenu:
                if balise_nettoyee.startswith("h1"):
                    style_courant = "h1"
                    elements_rendus.append(("\n\n🔥 ", "h1"))
                elif balise_nettoyee.startswith("h2") or balise_nettoyee.startswith("h3"):
                    style_courant = "h2"
                    elements_rendus.append(("\n\n📍 ", "h2"))
                elif balise_nettoyee in ["/h1", "/h2", "/h3"]:
                    style_courant = "normal"
                    elements_rendus.append(("\n", "normal"))
                elif balise_nettoyee.startswith("p") or balise_nettoyee.startswith("tr"):
                    elements_rendus.append(("\n", "normal"))
                elif balise_nettoyee == "/p":
                    elements_rendus.append(("\n", "normal"))
                
                # Détection des liens DuckDuckGo en mode recherche
                if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                    elements_rendus.append(("\n\n✨ [RÉSULTAT] : ", "lien"))
                    style_courant = "lien"
                elif balise_nettoyee == "/a":
                    style_courant = "normal"
                    
        elif dans_balise:
            balise_courante += char
        else:
            if not ignorer_contenu:
                if char not in ['\t', '\r']:
                    # On accumule le texte dans le style actif
                    if elements_rendus and elements_rendus[-1][1] == style_courant:
                        # Optimisation : on fusionne avec le bloc précédent s'il a le même style
                        elements_rendus[-1] = (elements_rendus[-1][0] + char, style_courant)
                    else:
                        elements_rendus.append((char, style_courant))
        i += 1
        
    return elements_rendus
```

### Étape 6.2 : Configurer les Feuilles de Style (Tags) sur l'affichage

Dans le constructeur `__init__` de notre classe `FenetreNavigateur`, nous allons configurer l'équivalent de la feuille de style par défaut du navigateur (*User Agent Stylesheet*).

```python
        # Zone d'affichage stylisée (scrolledtext)
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Helvetica", 11), wrap=tk.WORD, bd=0, padx=20, pady=20)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        
        # ─── CONFIGURATION DES STYLES (SIMULATION MOTEUR DE PEINTURE / CSS) ───
        # Style normal
        self.zone_affichage.tag_config("normal", font=("Helvetica", 11), foreground="#ffffff")
        
        # Style H1 (Grand, Gras, Apple Blue)
        self.zone_affichage.tag_config("h1", font=("Helvetica", 22, "bold"), foreground="#007aff", spacing1=10, spacing3=10)
        
        # Style H2 (Moyen, Gras, Blanc brillant)
        self.zone_affichage.tag_config("h2", font=("Helvetica", 15, "bold"), foreground="#ffffff", spacing1=8, spacing3=8)
        
        # Style Lien (Bleu souligné)
        self.zone_affichage.tag_config("lien", font=("Helvetica", 11, "underline"), foreground="#54a0ff")
```

### Étape 6.3 : Peindre les éléments à l'écran (Painting Engine)

Enfin, nous modifions la fin de notre méthode `charger_page` pour qu'elle boucle sur les éléments renvoyés par notre parseur et les insère dans le ScrolledText accompagnés de leur tag de style respectif.

Voici la structure de la phase de rendu final à la fin de `charger_page` :

```python
        elements_a_afficher = moteur_de_rendu_graphique(html_pur, action)
        self.zone_affichage.delete('1.0', tk.END)
        
        # En-tête informatif réseau style BUT R&T
        recap = f"[INTENTION: {action} | COUCHE TRANSPORT: TCP + TLS | PORT ACCÈS: {port}]\n"
        recap += "="*75 + "\n\n"
        self.zone_affichage.insert(tk.END, recap, "normal")
        
        # Phase de "Painting"
        for texte, style in elements_a_afficher:
            self.zone_affichage.insert(tk.END, texte, style)
```

### Étape 6.4 : Code final unifié et stylisé (v7)

Crée un fichier nommé `rawbrowser_v7.py` et intègre le code final et robuste ci-dessous. Tu disposes désormais d'un véritable navigateur web autonome, sécurisé, tolérant aux redirections et interprétant de manière sémantique les titres et les liens hypertextes !

```python
import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox, scrolledtext

def analyser_saisie(saisie):
    """
    Analyse intelligente : nettoie les protocoles et force la bascule
    sur le port sécurisé 443 (HTTPS) pour le web moderne.
    """
    saisie = saisie.strip()
    saisie = saisie.replace("http://", "").replace("https://", "")

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        print(f"[#] Extraction adresse directe : {saisie}")
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 443, chemin
    else:
        print(f"[#] Préparation de la requête de recherche : '{saisie}'")
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 443, chemin

def recuperer_page(hote, port, chemin):
    """Se connecte de manière robuste en enveloppant le socket avec TLS."""
    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(5.0)

        if port == 443:
            contexte_ssl = ssl.create_default_context()
            contexte_ssl.check_hostname = False
            contexte_ssl.verify_mode = ssl.CERT_NONE
            s = contexte_ssl.wrap_socket(sock_standard, server_hostname=hote)
        else:
            s = sock_standard

        s.connect((hote, port))

        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) MiniNavigatorRT/3.0\r\n"
            f"Connection: close\r\n\r\n"
        )
        s.send(requete.encode('utf-8'))

        reponse = b""
        while True:
            morceau = s.recv(4096)
            if not morceau:
                break
            reponse += morceau

        s.close()
        return reponse.decode('utf-8', errors='ignore')
    except Exception as e:
        return f"Erreur de connexion : {e}"

def separer_http(reponse_complete):
    if "\r\n\r\n" in reponse_complete:
        return reponse_complete.split("\r\n\r\n", 1)
    return "Pas d'en-têtes valides", reponse_complete

def moteur_de_rendu_graphique(html, type_action):
    """
    Analyse le HTML et extrait des blocs de texte associés à des styles.
    Gère l'alignement et les couleurs basiques (simulation CSS/HTML).
    """
    elements_rendus = []
    
    dans_balise = False
    balise_courante = ""
    ignorer_contenu = False
    bloc_a_ignorer = ""
    style_courant = "normal"
    
    i = 0
    while i < len(html):
        char = html[i]
        
        if char == "<":
            dans_balise = True
            balise_courante = ""
            
        elif char == ">":
            dans_balise = False
            balise_nettoyee = balise_courante.lower().strip()
            
            if balise_nettoyee.startswith("script") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "script"
            elif balise_nettoyee.startswith("style") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "style"
            elif balise_nettoyee == f"/{bloc_a_ignorer}" and ignorer_contenu:
                ignorer_contenu = False
                bloc_a_ignorer = ""
                i += 1
                continue
            
            if not ignorer_contenu:
                if balise_nettoyee.startswith("h1"):
                    style_courant = "h1"
                    elements_rendus.append(("\n\n🔥 ", "h1"))
                elif balise_nettoyee.startswith("h2") or balise_nettoyee.startswith("h3"):
                    style_courant = "h2"
                    elements_rendus.append(("\n\n📍 ", "h2"))
                elif balise_nettoyee in ["/h1", "/h2", "/h3"]:
                    style_courant = "normal"
                    elements_rendus.append(("\n", "normal"))
                elif balise_nettoyee.startswith("p") or balise_nettoyee.startswith("tr"):
                    elements_rendus.append(("\n", "normal"))
                elif balise_nettoyee == "/p":
                    elements_rendus.append(("\n", "normal"))
                
                if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                    elements_rendus.append(("\n\n✨ [RÉSULTAT] : ", "lien"))
                    style_courant = "lien"
                elif balise_nettoyee == "/a":
                    style_courant = "normal"
                    
        elif dans_balise:
            balise_courante += char
        else:
            if not ignorer_contenu:
                if char not in ['\t', '\r']:
                    if elements_rendus and elements_rendus[-1][1] == style_courant:
                        elements_rendus[-1] = (elements_rendus[-1][0] + char, style_courant)
                    else:
                        elements_rendus.append((char, style_courant))
        i += 1
        
    return elements_rendus

class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("Sisyphe — Le Navigateur R&T (v7 Sécurisé & Stylisé)")
        self.root.geometry("950x650")
        self.root.configure(bg="#1e1e1e")

        # Barre de navigation
        self.barre_outils = tk.Frame(root, bg="#2d2d2d", padx=10, pady=10)
        self.barre_outils.pack(fill=tk.X)

        self.label_url = tk.Label(self.barre_outils, text="🌐 Recherche / URL :", bg="#2d2d2d", fg="#ffffff", font=("Helvetica", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(0, 10))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#1e1e1e", fg="#ffffff", insertbackground="white", font=("Helvetica", 11), bd=0, highlightthickness=1, highlightbackground="#555555")
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, ipady=4)
        self.barre_adresse.insert(0, "fr.wikipedia.org/wiki/Réseau_informatique") 
        self.barre_adresse.bind("<Return>", lambda event: self.charger_page())

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=self.charger_page, bg="#007aff", fg="#ffffff", activebackground="#0056b3", activeforeground="#ffffff", font=("Helvetica", 10, "bold"), bd=0, padx=15, pady=3)
        self.bouton_aller.pack(side=tk.LEFT, padx=(10, 0))

        # Zone d'affichage stylisée (scrolledtext)
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Helvetica", 11), wrap=tk.WORD, bd=0, padx=20, pady=20)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        
        # ─── CONFIGURATION DES STYLES (SIMULATION MOTEUR DE PEINTURE / CSS) ───
        self.zone_affichage.tag_config("normal", font=("Helvetica", 11), foreground="#ffffff")
        self.zone_affichage.tag_config("h1", font=("Helvetica", 22, "bold"), foreground="#007aff", spacing1=10, spacing3=10)
        self.zone_affichage.tag_config("h2", font=("Helvetica", 15, "bold"), foreground="#ffffff", spacing1=8, spacing3=8)
        self.zone_affichage.tag_config("lien", font=("Helvetica", 11, "underline"), foreground="#54a0ff")
        
        self.zone_affichage.insert(tk.END, "Tapez un mot-clé ou une adresse web directe...", "normal")

    def charger_page(self):
        saisie = self.barre_adresse.get()
        if not saisie: return

        self.zone_affichage.delete('1.0', tk.END)
        self.zone_affichage.insert(tk.END, f"[*] Établissement de la liaison sécurisée pour : {saisie}...\n", "normal")
        self.root.update() 

        action, hote, port, chemin = analyser_saisie(saisie)
        
        # On lance une boucle pour suivre les redirections (max 5 pour éviter les boucles infinies)
        redirections_max = 5
        while redirections_max > 0:
            reponse_brute = recuperer_page(hote, port, chemin)
            
            if "Erreur de connexion" in reponse_brute:
                messagebox.showerror("Erreur Réseau Sécurisée", reponse_brute)
                self.zone_affichage.delete('1.0', tk.END)
                return

            entetes, html_pur = separer_http(reponse_brute)
            
            # --- LOGIQUE DE REDIRECTION ---
            premiere_ligne = entetes.split("\r\n")[0]
            if "301" in premiere_ligne or "302" in premiere_ligne:
                nouvelle_url = ""
                for ligne in entetes.split("\r\n"):
                    if ligne.lower().startswith("location:"):
                        nouvelle_url = ligne.split(":", 1)[1].strip()
                        break
                
                if nouvelle_url:
                    print(f"[➔] Redirection détectée vers : {nouvelle_url}")
                    action, hote, port, chemin = analyser_saisie(nouvelle_url)
                    redirections_max -= 1
                    continue
            
            break

        elements_a_afficher = moteur_de_rendu_graphique(html_pur, action)
        self.zone_affichage.delete('1.0', tk.END)
        
        # En-tête informatif réseau style BUT R&T
        recap = f"[INTENTION: {action} | COUCHE TRANSPORT: TCP + TLS | PORT ACCÈS: {port}]\n"
        recap += "="*75 + "\n\n"
        self.zone_affichage.insert(tk.END, recap, "normal")
        
        # Painting
        for texte, style in elements_a_afficher:
            self.zone_affichage.insert(tk.END, texte, style)

if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
```

---

## 🚀 PALIER 7 : Vers le Web Rétro des Années 90 (notgoogle_v1.py)

Notre version 7 commence à matérialiser l'impact des feuilles de style avec la typographie Helvetica, les titres imposants de couleur bleue et les espacements de paragraphes. Cependant, l'écart avec un navigateur moderne demeure immense.

### 🔍 Pourquoi y a-t-il un tel écart avec le navigateur moderne ?

Sur le vrai web contemporain, le rendu est infiniment complexe. Wikipédia et les grands sites mondiaux exploitent :
* **Des grilles et positionnements avancés (Flexbox, CSS Grid)** pour aligner des menus de manière fluide.
* **Des blocs conteneurs complexes (`<div>`)** pour générer des bordures, des fonds et des espacements précis.
* **Le chargement de ressources médias (`<img>`, polices)** de façon asynchrone pour agrémenter visuellement le texte.

Dans notre zone de texte `Tkinter`, le contenu s'affiche de façon linéaire : les paragraphes et les titres s'empilent. Émuler un moteur de positionnement physique bidimensionnel complet est un défi qui demande plusieurs millions de lignes de code (comme Blink ou WebKit).

### 💡 L'astuce pour se rapprocher du Google des années 90 !

Pour contourner cette limite technique tout en impressionnant tes enseignants, nous pouvons viser le **Web Rétro (1995-1998)** ! À cette époque, le web était par nature linéaire et textuel (pas de Flexbox ni de Grid).

Nous allons implémenter deux innovations majeures très gratifiantes au sein de notre moteur :
1. **L'alignement centré** : Interpréter la balise `<center>` pour centrer élégamment le texte (très populaire pour les logos de l'époque).
2. **Le support des formulaires interactifs** : Interpréter les balises `<input>` et `<button>` pour générer à la volée de véritables barres de saisie blanches et des boutons physiques rétro natifs au beau milieu de notre document textuel !

Nous passons ainsi du script de navigation pure au projet **NotGoogle (v1)**.

### Étape 7.1 : Le Moteur de Rendu avec détection de l'alignement et des composants interactifs

Notre nouvelle fonction `moteur_de_rendu_graphique` va suivre l'état de l'alignement (`gauche` ou `centre`) au fil de sa lecture et repérer la présence de balises d'entrée pour renvoyer des marqueurs de composants spéciaux.

```python
def moteur_de_rendu_graphique(html, type_action):
    """
    Analyse le HTML et extrait des blocs de texte associés à des styles.
    Gère l'alignement et les couleurs basiques (simulation CSS/HTML).
    """
    elements_rendus = []
    
    dans_balise = False
    balise_courante = ""
    ignorer_contenu = False
    bloc_a_ignorer = ""
    
    # Prise en compte de l'alignement (Simulation CSS / Attributs HTML)
    alignement_courant = "gauche" # Peut être "gauche" ou "centre"
    style_courant = "normal"
    
    i = 0
    while i < len(html):
        char = html[i]
        
        if char == "<":
            dans_balise = True
            balise_courante = ""
            
        elif char == ">":
            dans_balise = False
            balise_nettoyee = balise_courante.lower().strip()
            
            # Gestion des blocs invisibles (Scripts / Styles)
            if balise_nettoyee.startswith("script") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "script"
            elif balise_nettoyee.startswith("style") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "style"
            elif balise_nettoyee == f"/{bloc_a_ignorer}" and ignorer_contenu:
                ignorer_contenu = False
                bloc_a_ignorer = ""
                i += 1
                continue
            
            if not ignorer_contenu:
                # --- NOUVEAUTÉ : Gestion de l'alignement rétro <center> ---
                if balise_nettoyee == "center":
                    alignement_courant = "centre"
                elif balise_nettoyee == "/center":
                    alignement_courant = "gauche"
                
                # --- NOUVEAUTÉ : Détection des barres de saisie (Inputs) ---
                elif balise_nettoyee.startswith("input"):
                    # On injecte un composant spécial "INPUT" pour la phase de peinture
                    elements_rendus.append(("[INPUT_FIELD]", "composant_input"))
                    continue
                elif balise_nettoyee.startswith("button") or (balise_nettoyee.startswith("input") and 'type="submit"' in balise_nettoyee):
                    elements_rendus.append(("[ BOUTON ]", "composant_bouton"))
                    continue
                
                # Structures standards
                elif balise_nettoyee.startswith("h1"):
                    style_courant = f"h1_{alignement_courant}"
                    elements_rendus.append(("\n\n🔥 ", style_courant))
                elif balise_nettoyee.startswith("h2") or balise_nettoyee.startswith("h3"):
                    style_courant = f"h2_{alignement_courant}"
                    elements_rendus.append(("\n\n📍 ", style_courant))
                elif balise_nettoyee in ["/h1", "/h2", "/h3"]:
                    style_courant = alignement_courant # Revient à normal_gauche ou normal_centre
                    elements_rendus.append(("\n", style_courant))
                elif balise_nettoyee.startswith("p") or balise_nettoyee.startswith("tr") or balise_nettoyee == "/p":
                    elements_rendus.append(("\n", style_courant))
                
                if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                    style_courant = "lien"
                    elements_rendus.append(("\n\n✨ [RÉSULTAT] : ", "lien"))
                elif balise_nettoyee == "/a":
                    style_courant = alignement_courant
                    
        elif dans_balise:
            balise_courante += char
        else:
            if not ignorer_contenu:
                if char not in ['\t', '\r']:
                    # On lie le texte au style ET à son alignement
                    tag_nom = f"normal_{alignement_courant}" if style_courant in ["gauche", "centre", "normal"] else style_courant
                    
                    if elements_rendus and elements_rendus[-1][1] == tag_nom:
                        elements_rendus[-1] = (elements_rendus[-1][0] + char, tag_nom)
                    else:
                        elements_rendus.append((char, tag_nom))
        i += 1
        
    return elements_rendus
```

### Étape 7.2 : Configuration des Styles et Alignements dans l'Interface Graphique

Dans le constructeur `__init__` de `FenetreNavigateur`, nous définissons les différents alignements et couleurs rétro (le titre principal centré jaune typique du logo de Google en 1998) :

```python
        # Zone d'affichage
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Helvetica", 11), wrap=tk.WORD, bd=0, padx=25, pady=25)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        
        # ─── CONFIGURATION DU MOTEUR DE PEINTURE (CSS & LAYOUT CONFIG) ───
        # Alignements à gauche
        self.zone_affichage.tag_config("normal_gauche", font=("Helvetica", 11), foreground="#ffffff", justify=tk.LEFT)
        self.zone_affichage.tag_config("h1_gauche", font=("Helvetica", 22, "bold"), foreground="#007aff", spacing1=10, justify=tk.LEFT)
        self.zone_affichage.tag_config("h2_gauche", font=("Helvetica", 15, "bold"), foreground="#ffffff", spacing1=8, justify=tk.LEFT)
        
        # NOUVEAUTÉ : Alignements centrés (Style Google 1998 / Annuaire)
        self.zone_affichage.tag_config("normal_centre", font=("Helvetica", 11), foreground="#ffffff", justify=tk.CENTER)
        self.zone_affichage.tag_config("h1_centre", font=("Helvetica", 24, "bold"), foreground="#ffcc00", spacing1=15, justify=tk.CENTER) # Jaune rétro
        self.zone_affichage.tag_config("h2_centre", font=("Helvetica", 16, "bold"), foreground="#007aff", spacing1=10, justify=tk.CENTER)
        
        # Liens
        self.zone_affichage.tag_config("lien", font=("Helvetica", 11, "underline"), foreground="#54a0ff", justify=tk.LEFT)
```

### Étape 7.3 : Phase de "Painting" Dynamique avec des widgets Tkinter

C'est ici que s'opère la magie. Tkinter permet d'ancrer de véritables composants graphiques actifs au sein d'un composant Text via la méthode `window_create`. Notre moteur de dessin va intercepter les tags de composants et instancier des champs de texte (`Entry`) et des boutons (`Button`) natifs.

Modifie la boucle de dessin à la fin de ta méthode `charger_page` :

```python
        # En-tête informatif réseau style BUT R&T
        recap = f"[NAVIGATEUR: NotGoogle v1 | COUCHE TRANSPORT: TCP + TLS | PORT: {port}]\n"
        recap += "="*80 + "\n\n"
        self.zone_affichage.insert(tk.END, recap, "normal_gauche")
        
        # Phase de Rendu et de Peinture (Painting Engine)
        for texte, style in elements_a_afficher:
            
            # Si le moteur rencontre un tag de composant, il dessine l'élément graphique interactif !
            if style == "composant_input":
                # On crée une vraie barre de saisie rétro blanche
                input_retro = tk.Entry(self.zone_affichage, bg="#ffffff", fg="#000000", font=("Helvetica", 10), width=30, bd=1, relief=tk.SUNKEN)
                # On l'injecte directement à l'emplacement du curseur de texte
                self.zone_affichage.window_create(tk.END, window=input_retro)
                
            elif style == "composant_button":
                # On crée un vrai bouton cliquable gris style Windows 95 / Google 98
                bouton_retro = tk.Button(self.zone_affichage, text="Rechercher", bg="#f0f0f0", fg="#000000", font=("Helvetica", 9), bd=2, relief=tk.RAISED)
                self.zone_affichage.window_create(tk.END, window=bouton_retro)
                
            else:
                # Sinon, on insère le texte stylisé normal ou centré
                self.zone_affichage.insert(tk.END, texte, style)
```

### Étape 7.4 : Code final unifié NotGoogle (v1)

Crée le script [notgoogle_v1.py](file:///home/briacl/Development/RawBrowser/notgoogle_v1.py) et assemble ce chef-d'œuvre. Si tu navigues sur des sites épurés ou de vieux annuaires de recherche, le contenu se centrera harmonieusement et de véritables zones de recherche rétro dessinées dynamiquement s'afficheront sur ton écran !

```python
import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox, scrolledtext

def analyser_saisie(saisie):
    """
    Analyse intelligente : nettoie les protocoles et force la bascule
    sur le port sécurisé 443 (HTTPS) pour le web moderne.
    """
    saisie = saisie.strip()
    
    # Nettoyage automatique si l'utilisateur saisit le protocole complet
    saisie = saisie.replace("http://", "").replace("https://", "")

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        print(f"[#] Extraction adresse directe : {saisie}")
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 443, chemin
    else:
        print(f"[#] Préparation de la requête de recherche : '{saisie}'")
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 443, chemin

def recuperer_page(hote, port, chemin):
    """Se connecte de manière robuste en enveloppant le socket avec TLS."""
    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(5.0)

        # Implémentation de la couche SSL/TLS pour le port 443
        if port == 443:
            contexte_ssl = ssl.create_default_context()
            # Tolérance aux pare-feu d'établissements/IUT qui modifient les certificats
            contexte_ssl.check_hostname = False
            contexte_ssl.verify_mode = ssl.CERT_NONE
            
            s = contexte_ssl.wrap_socket(sock_standard, server_hostname=hote)
        else:
            s = sock_standard

        s.connect((hote, port))

        # Envoi de la requête HTTP/1.1 avec en-têtes réalistes (évite les blocages anti-bots)
        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) MiniNavigatorRT/3.0\r\n"
            f"Connection: close\r\n\r\n"
        )
        s.send(requete.encode('utf-8'))

        reponse = b""
        while True:
            morceau = s.recv(4096)
            if not morceau:
                break
            reponse += morceau

        s.close()
        # 'ignore' protège des crashs d'encodage sur les symboles ou emojis complexes
        return reponse.decode('utf-8', errors='ignore')
        
    except Exception as e:
        return f"Erreur de connexion : {e}"

def separer_http(reponse_complete):
    if "\r\n\r\n" in reponse_complete:
        return reponse_complete.split("\r\n\r\n", 1)
    return "Pas d'en-têtes valides", reponse_complete

def moteur_de_rendu_graphique(html, type_action):
    """
    Analyse le HTML et extrait des blocs de texte associés à des styles.
    Gère l'alignement et les couleurs basiques (simulation CSS/HTML).
    """
    elements_rendus = []
    
    dans_balise = False
    balise_courante = ""
    ignorer_contenu = False
    bloc_a_ignorer = ""
    
    # Prise en compte de l'alignement (Simulation CSS / Attributs HTML)
    alignement_courant = "gauche" # Peut être "gauche" ou "centre"
    style_courant = "normal"
    
    i = 0
    while i < len(html):
        char = html[i]
        
        if char == "<":
            dans_balise = True
            balise_courante = ""
            
        elif char == ">":
            dans_balise = False
            balise_nettoyee = balise_courante.lower().strip()
            
            # Gestion des blocs invisibles (Scripts / Styles)
            if balise_nettoyee.startswith("script") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "script"
            elif balise_nettoyee.startswith("style") and not ignorer_contenu:
                ignorer_contenu = True
                bloc_a_ignorer = "style"
            elif balise_nettoyee == f"/{bloc_a_ignorer}" and ignorer_contenu:
                ignorer_contenu = False
                bloc_a_ignorer = ""
                i += 1
                continue
            
            if not ignorer_contenu:
                # --- NOUVEAUTÉ : Gestion de l'alignement rétro <center> ---
                if balise_nettoyee == "center":
                    alignement_courant = "centre"
                elif balise_nettoyee == "/center":
                    alignement_courant = "gauche"
                
                # --- NOUVEAUTÉ : Détection des barres de saisie (Inputs) ---
                elif balise_nettoyee.startswith("input"):
                    # On injecte un composant spécial "INPUT" pour la phase de peinture
                    elements_rendus.append(("[INPUT_FIELD]", "composant_input"))
                    continue
                elif balise_nettoyee.startswith("button") or (balise_nettoyee.startswith("input") and 'type="submit"' in balise_nettoyee):
                    elements_rendus.append(("[ BOUTON ]", "composant_bouton"))
                    continue
                
                # Structures standards
                elif balise_nettoyee.startswith("h1"):
                    style_courant = f"h1_{alignement_courant}"
                    elements_rendus.append(("\n\n🔥 ", style_courant))
                elif balise_nettoyee.startswith("h2") or balise_nettoyee.startswith("h3"):
                    style_courant = f"h2_{alignement_courant}"
                    elements_rendus.append(("\n\n📍 ", style_courant))
                elif balise_nettoyee in ["/h1", "/h2", "/h3"]:
                    style_courant = alignement_courant # Revient à normal_gauche ou normal_centre
                    elements_rendus.append(("\n", style_courant))
                elif balise_nettoyee.startswith("p") or balise_nettoyee.startswith("tr") or balise_nettoyee == "/p":
                    elements_rendus.append(("\n", style_courant))
                
                if type_action == "RECHERCHE" and 'class="result__url"' in balise_courante:
                    style_courant = "lien"
                    elements_rendus.append(("\n\n✨ [RÉSULTAT] : ", "lien"))
                elif balise_nettoyee == "/a":
                    style_courant = alignement_courant
                    
        elif dans_balise:
            balise_courante += char
        else:
            if not ignorer_contenu:
                if char not in ['\t', '\r']:
                    # On lie le texte au style ET à son alignement
                    tag_nom = f"normal_{alignement_courant}" if style_courant in ["gauche", "centre", "normal"] else style_courant
                    
                    if elements_rendus and elements_rendus[-1][1] == tag_nom:
                        elements_rendus[-1] = (elements_rendus[-1][0] + char, tag_nom)
                    else:
                        elements_rendus.append((char, tag_nom))
        i += 1
        
    return elements_rendus

class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("NotGoogle — Le Navigateur Rétro 90s (v1)")
        self.root.geometry("950x650")
        self.root.configure(bg="#1e1e1e")

        # Barre de navigation
        self.barre_outils = tk.Frame(root, bg="#2d2d2d", padx=10, pady=10)
        self.barre_outils.pack(fill=tk.X)

        self.label_url = tk.Label(self.barre_outils, text="🌐 Recherche / URL :", bg="#2d2d2d", fg="#ffffff", font=("Helvetica", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(0, 10))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#1e1e1e", fg="#ffffff", insertbackground="white", font=("Helvetica", 11), bd=0, highlightthickness=1, highlightbackground="#555555")
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, ipady=4)
        self.barre_adresse.insert(0, "fr.wikipedia.org/wiki/Réseau_informatique") 
        self.barre_adresse.bind("<Return>", lambda event: self.charger_page())

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=self.charger_page, bg="#007aff", fg="#ffffff", activebackground="#0056b3", activeforeground="#ffffff", font=("Helvetica", 10, "bold"), bd=0, padx=15, pady=3)
        self.bouton_aller.pack(side=tk.LEFT, padx=(10, 0))

        # Zone d'affichage (scrolledtext)
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Helvetica", 11), wrap=tk.WORD, bd=0, padx=25, pady=25)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        
        # ─── CONFIGURATION DU MOTEUR DE PEINTURE (CSS & LAYOUT CONFIG) ───
        # Alignements à gauche
        self.zone_affichage.tag_config("normal_gauche", font=("Helvetica", 11), foreground="#ffffff", justify=tk.LEFT)
        self.zone_affichage.tag_config("h1_gauche", font=("Helvetica", 22, "bold"), foreground="#007aff", spacing1=10, justify=tk.LEFT)
        self.zone_affichage.tag_config("h2_gauche", font=("Helvetica", 15, "bold"), foreground="#ffffff", spacing1=8, justify=tk.LEFT)
        
        # NOUVEAUTÉ : Alignements centrés (Style Google 1998 / Annuaire)
        self.zone_affichage.tag_config("normal_centre", font=("Helvetica", 11), foreground="#ffffff", justify=tk.CENTER)
        self.zone_affichage.tag_config("h1_centre", font=("Helvetica", 24, "bold"), foreground="#ffcc00", spacing1=15, justify=tk.CENTER) # Jaune rétro
        self.zone_affichage.tag_config("h2_centre", font=("Helvetica", 16, "bold"), foreground="#007aff", spacing1=10, justify=tk.CENTER)
        
        # Liens
        self.zone_affichage.tag_config("lien", font=("Helvetica", 11, "underline"), foreground="#54a0ff", justify=tk.LEFT)
        
        self.zone_affichage.insert(tk.END, "Tapez un mot-clé ou une adresse web directe...", "normal_gauche")

    def charger_page(self):
        saisie = self.barre_adresse.get()
        if not saisie: return

        self.zone_affichage.delete('1.0', tk.END)
        self.zone_affichage.insert(tk.END, f"[*] Établissement de la liaison sécurisée pour : {saisie}...\n", "normal_gauche")
        self.root.update() 

        action, hote, port, chemin = analyser_saisie(saisie)
        
        # On lance une boucle pour suivre les redirections (max 5 pour éviter les boucles infinies)
        redirections_max = 5
        while redirections_max > 0:
            reponse_brute = recuperer_page(hote, port, chemin)
            
            if "Erreur de connexion" in reponse_brute:
                messagebox.showerror("Erreur Réseau Sécurisée", reponse_brute)
                self.zone_affichage.delete('1.0', tk.END)
                return

            entetes, html_pur = separer_http(reponse_brute)
            
            # --- LOGIQUE DE REDIRECTION ---
            # On cherche si le serveur nous dit "301" ou "302" dans la première ligne des en-têtes
            premiere_ligne = entetes.split("\r\n")[0]
            if "301" in premiere_ligne or "302" in premiere_ligne:
                # On cherche la ligne "Location:" dans les en-têtes pour savoir où aller
                nouvelle_url = ""
                for ligne in entetes.split("\r\n"):
                    if ligne.lower().startswith("location:"):
                        nouvelle_url = ligne.split(":", 1)[1].strip()
                        break
                
                if nouvelle_url:
                    print(f"[➔] Redirection détectée vers : {nouvelle_url}")
                    action, hote, port, chemin = analyser_saisie(nouvelle_url)
                    redirections_max -= 1
                    continue
            
            break

        elements_a_afficher = moteur_de_rendu_graphique(html_pur, action)
        self.zone_affichage.delete('1.0', tk.END)
        
        # En-tête informatif réseau style BUT R&T
        recap = f"[NAVIGATEUR: NotGoogle v1 | COUCHE TRANSPORT: TCP + TLS | PORT: {port}]\n"
        recap += "="*80 + "\n\n"
        self.zone_affichage.insert(tk.END, recap, "normal_gauche")
        
        # Phase de Rendu et de Peinture (Painting Engine)
        for texte, style in elements_a_afficher:
            
            # Si le moteur rencontre un tag de composant, il dessine l'élément graphique interactif !
            if style == "composant_input":
                # On crée une vraie barre de saisie rétro blanche
                input_retro = tk.Entry(self.zone_affichage, bg="#ffffff", fg="#000000", font=("Helvetica", 10), width=30, bd=1, relief=tk.SUNKEN)
                # On l'injecte directement à l'emplacement du curseur de texte
                self.zone_affichage.window_create(tk.END, window=input_retro)
                
            elif style == "composant_button":
                # On crée un vrai bouton cliquable gris style Windows 95 / Google 98
                bouton_retro = tk.Button(self.zone_affichage, text="Rechercher", bg="#f0f0f0", fg="#000000", font=("Helvetica", 9), bd=2, relief=tk.RAISED)
                self.zone_affichage.window_create(tk.END, window=bouton_retro)
                
            else:
                # Sinon, on insère le texte stylisé normal ou centré
                self.zone_affichage.insert(tk.END, texte, style)

if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
```

C'est une masterclass absolue pour un projet d'étudiant en première année : avoir un moteur capable de générer dynamiquement des interfaces graphiques interactives à partir de balises HTML distantes !

---

## 🧪 Exercices & Prolongements (Pour aller plus loin)

Si tu as terminé le TP en avance, relève ces défis de développement :

1. **L'interactivité des résultats** : En mode recherche, trouve une astuce pour capturer les URLs cachées dans les résultats, stocke-les dans un tableau, et propose à l'utilisateur de cliquer ou de saisir un chiffre pour charger directement l'un des résultats trouvés.
2. **Affichage des Headers** : Ajoute un bouton ou un volet dans ton interface Tkinter pour afficher les en-têtes HTTP bruts (`Server`, `Content-Type`, `Cache-Control`) reçus lors de la requête, afin de pouvoir analyser la réponse système du serveur web distant.
3. **Formulaire de recherche fonctionnel** : Fais en sorte que la saisie dans l'input généré dynamiquement et le clic sur le bouton "Rechercher" relancent automatiquement une recherche sur DuckDuckGo !

---

Ce document est maintenant parfaitement aligné avec l'évolution de tes scripts, mêlant théorie réseau et pratique concrète. Tu peux l'inclure tel quel dans tes supports d'études ou ton homelab !
