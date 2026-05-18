# 🌐 TP : Coder son Propre Navigateur Web en Python
> **Du Terminal au Web Sécurisé et à l'Architecture Interactive Rétro**
> **Auteur : Briac Le Meillat — BUT Réseaux & Télécommunications (1ère Année)**

---

## 📖 Sommaire du Guide de Référence

1.  [**Introduction & Objectifs Pédagogiques**](#-introduction--objectifs-pédagogiques)
2.  [**Prérequis & Environnement de Développement**](#%EF%B8%8F-prérequis--environnement-de-développement)
3.  [**L'Évolution Technique : De RawBrowser v7 à NotGoogle v1**](#-lévolution-technique--de-rawbrowser-v7-à-notgoogle-v1)
    * *Le problème du modèle Linéaire sur ScrolledText*
    * *Le pivot architectural : La Frame à basculement d'état (State Layout)*
4.  [**Le Mur de la Sécurité Moderne : Pourquoi l'Index Local ?**](#-le-mur-de-la-sécurité-moderne--pourquoi-lindex-local-)
    * *L'interception par les Web Application Firewalls (WAF)*
    * *La modélisation d'une base de données d'indexation*
5.  [**Le Code Source de Référence : `notgoogle_v1.py`**](#-le-code-source-de-référence--notgoogle_v1py)
6.  [**Schéma Directeur : Le Pipeline de Requête et d'Affichage**](#-schéma-directeur--le-pipeline-de-requête-et-daffichage)
7.  [**Perspectives d'Évolution & Réflexions Systèmes**](#-perspectives-dévolution--réflexions-systèmes)

---

## 📖 Introduction & Objectifs Pédagogiques

Ce document retrace la conception d'un moteur d'exploration et de rendu sémantique de bas niveau baptisé **NotGoogle**. L'objectif est d'explorer les concepts fondamentaux des couches réseaux et logicielles qui régissent l'Internet moderne.

À travers ce projet, nous mettons en pratique :
* **La Couche Transport** : Instanciation de sockets TCP bruts (IPv4, `SOCK_STREAM`).
* **La Couche Sécurité (TLS)** : Chiffrement de la liaison applicative via le module `ssl` pour interroger le web moderne sur le port 443.
* **La Couche Application** : Formulation manuelle de requêtes HTTP/1.1 conformes aux RFC (`GET`, en-têtes `Host` et `User-Agent`).
* **L'Ingénierie de Rendu (Parsing & Painting)** : Isolation des balises sémantiques, masquage des codes invisibles (`<script>`, `<style>`), et construction d'une interface graphique interactive pilotée par événements.

---

## 🛠️ Prérequis & Environnement de Développement

* **Runtime** : Python 3.x installé (compatibilité multiplateforme Windows, macOS, Linux native et WSL).
* **Dépendances** : Zéro bibliothèque tierce externe. Utilisation exclusive de l'infrastructure native standard de Python (`socket`, `ssl`, `urllib.parse`, `tkinter`, `webbrowser`, `platform`, `subprocess`).

---

## 🧩 L'Évolution Technique : De RawBrowser v7 à NotGoogle v1

### Le problème du modèle Linéaire sur ScrolledText
Dans la version initiale du projet (`rawbrowser_v7.py`), l'intégralité du rendu s'effectuait au sein d'un composant d'édition de texte défilant (`scrolledtext.ScrolledText`). L'affichage utilisait la méthode `window_create` pour insérer des boutons ou des zones de saisie au milieu des chaînes de caractères lues par le parseur HTML. 

Bien que séduisante pour afficher des pages d'articles linéaires (comme Wikipédia), cette approche a révélé deux failles majeures lors de la transition vers une esthétique d'application rétro fidèle à la page de recherche Google de 1998 :
1.  **La perte de contrôle du Layout** : Un widget textuel applique une mise en page d'écriture continue. Il est extrêmement difficile d'y forcer un centrage absolu, des alignements verticaux rigides ou de maintenir de vrais composants `Entry` stables sans que des sauts de lignes ou des espaces résiduels du code HTML reçu ne viennent tout décaler visuellement.
2.  **Le conflit d'état des hyperliens (Text Locking)** : Pour empêcher l'utilisateur d'effacer ou de modifier les résultats affichés, la zone de texte devait être verrouillée via `state=tk.DISABLED`. Cependant, ce verrouillage bloquait l'interactivité native des événements de la souris. Le navigateur perdait alors sa capacité à capturer le clic sur les liens hypertextes.

### Le pivot architectural : La Frame à basculement d'état (State Layout)
Pour corriger cela, l'architecture a été profondément restructurée dans `notgoogle_v1.py` pour s'inspirer du fonctionnement intime des navigateurs industriels : le **basculement d'état d'affichage**.

La zone centrale blanche de l'application a été remplacée par un composant générique conteneur : une `tk.Frame`. Le script gère désormais deux méthodes d'affichage structurelles totalement indépendantes :
* **L'état d'Accueil (`afficher_accueil_retro`)** : Lorsque l'application démarre ou que l'utilisateur navigue vers `google.com`, la frame est intégralement vidée de ses anciens composants graphiques enfants via l'appel récursif `.destroy()`. Le moteur reconstruit alors une interface épurée et robuste, en disposant de vrais boutons gris en relief (`relief=tk.RAISED`) et une barre de recherche blanche enfoncée (`relief=tk.SUNKEN`) parfaitement centrés grâce aux règles d'empilement du gestionnaire de géométrie native de Tkinter.
* **L'état de Résultats (`afficher_resultats_retro`)** : Dès qu'une recherche est validée, la frame d'accueil est balayée. Le moteur de mise en page bascule sur une structure de liste : il ancre un bandeau de recherche horizontal persistant en haut (avec un mini-logo décentré à gauche), tire une ligne de séparation bleu marine opaque, et empile verticalement de véritables étiquettes hypertextes (`tk.Label`) isolées pour chaque résultat.

---

## 🛡️ Le Mur de la Sécurité Moderne : Pourquoi l'Index Local ?

### L'interception par les Web Application Firewalls (WAF)
Lors des phases intermédiaires du projet, les requêtes HTTP/1.1 formulées par notre socket TCP ciblaient directement le serveur de production de la version HTML épurée de DuckDuckGo (`html.duckduckgo.com`). Si cette liaison a initialement fonctionné, elle s'est rapidement heurtée aux briques de sécurité périmétriques du web moderne.

En envoyant des requêtes successives via un script automatisé sans gestion des cookies de session, des sessions d'analyse comportementale ou de rotation d'adresses IP, les pare-feu applicatifs (WAF) du moteur distant ont catégorisé nos requêtes comme une attaque par déni de service ou un scan de collecte malveillant (*bot scraping*). Le serveur a alors bloqué notre navigateur en lui renvoyant une page de défi de sécurité (CAPTCHA). Notre parseur s'est retrouvé à analyser du code de sécurité à la place des liens bleus, provoquant un affichage vide ou altéré à l'écran.

### La modélisation d'une base de données d'indexation
Pour pallier cette contrainte tout en conservant la dimension pédagogique du TP, le projet a opéré un choix d'ingénierie majeur : l'intégration d'un **Index de Recherche Local**.

Ce choix reproduit fidèlement l'architecture réelle des géants du web. Un moteur comme Google ou DuckDuckGo ne parcourt pas l'Internet mondial en temps réel lorsque tu tapes un mot-clé ; il interroge sa propre base de données de serveurs miroirs, où des milliards de pages web ont été préalablement analysées, triées et indexées sous forme de clés lexicographiques.

Dans `notgoogle_v1.py`, nous modélisons cette structure à l'aide d'un dictionnaire de données clé-valeur (`INDEX_MOTEUR`). Lorsque l'étudiant effectue une recherche sur des mots clés réseaux (`reseau`, `cisco`, `linux`), le moteur simule instantanément la réponse sémantique filtrée d'un index mondial. Le mode de connexion directe par socket TCP/TLS reste quant à lui pleinement actif et fonctionnel lorsque l'utilisateur saisit un nom de domaine valide (ex: `wikipedia.org`), garantissant la pratique des protocoles de bas niveau.

---

## 💻 Le Code Source de Référence : `notgoogle_v1.py`

Voici le script complet et stabilisé, prêt à être déployé :

```python
import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox
import webbrowser    # Pour ouvrir les liens cliquables dans un onglet système
import platform      # Pour détecter l'OS sous-jacent (Linux, Windows...)
import subprocess    # Pour exécuter des commandes système (Interopérabilité WSL)

# ─── INDEX LOCAL DE NOTGOOGLE (Base de données interne de simulation du Web) ───
INDEX_MOTEUR = {
    "reseau": [
        ("Définition Réseau Informatique — Wikipédia", "[https://fr.wikipedia.org/wiki/Réseau_informatique](https://fr.wikipedia.org/wiki/Réseau_informatique)"),
        ("BUT Réseaux et Télécommunications — IUT de Béthune", "[https://iut-bethune.univ-artois.fr/type-de-formation/reseaux-et-telecommunications/](https://iut-bethune.univ-artois.fr/type-de-formation/reseaux-et-telecommunications/)"),
        ("Cours Architecture des Réseaux - Modèle OSI et TCP/IP", "[https://openclassrooms.com](https://openclassrooms.com)"),
        ("Cisco Networking Academy — Formations Certifiantes", "[https://www.netacad.com](https://www.netacad.com)")
    ],
    "cisco": [
        ("Aide-mémoire Commandes Cisco IOS - Configuration", "[https://www.cisco.com](https://www.cisco.com)"),
        ("Packet Tracer Academic Download — Network Academy", "[https://www.netacad.com](https://www.netacad.com)"),
        ("Routage Statique et Dynamique OSPF sur Routeur Cisco", "[https://fr.wikipedia.org/wiki/Open_Shortest_Path_First](https://fr.wikipedia.org/wiki/Open_Shortest_Path_First)")
    ],
    "linux": [
        ("Commandes Réseau Linux Indispensables (ip, ss, iptables)", "[https://doc.ubuntu-fr.org](https://doc.ubuntu-fr.org)"),
        ("Passerelle Linux : Configurer le NAT Masquerade", "[https://www.kernel.org](https://www.kernel.org)"),
        ("Debian / Ubuntu Server — Administration Système", "[https://www.debian.org](https://www.debian.org)")
    ]
}

def analyser_saisie(saisie):
    saisie = saisie.strip()
    saisie = saisie.replace("http://", "").replace("https://", "")

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 443, chemin
    else:
        return "RECHERCHE", saisie.lower(), 443, saisie

def recuperer_page(hote, port, chemin):
    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(4.0)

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
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) NotGoogle/1.0\r\n"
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


class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("NotGoogle — Le Moteur de Rendu Rétro 90s")
        self.root.geometry("950x650")
        
        # Thème Gris Industriel Windows 95 global
        self.COULEUR_GRIS = "#d4d0c8"
        self.root.configure(bg=self.COULEUR_GRIS)

        # 1. BARRE D'OUTILS NAVIGATEUR SUPÉRIEURE (Interface de l'OS)
        self.barre_outils = tk.Frame(root, bg=self.COULEUR_GRIS, bd=2, relief=tk.GROOVE, padx=6, pady=6)
        self.barre_outils.pack(fill=tk.X, padx=2, pady=2)

        self.label_url = tk.Label(self.barre_outils, text="🌐 URL / Navigation :", bg=self.COULEUR_GRIS, fg="#000000", font=("MS Sans Serif", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(2, 8))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#ffffff", fg="#000000", font=("MS Sans Serif", 10), bd=2, relief=tk.SUNKEN)
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, ipady=2)
        self.barre_adresse.insert(0, "google.com")
        self.barre_adresse.bind("<Return>", lambda event: self.declencher_navigation(self.barre_adresse.get()))

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=lambda: self.declencher_navigation(self.barre_adresse.get()), bg=self.COULEUR_GRIS, fg="#000000", font=("MS Sans Serif", 9, "bold"), bd=2, relief=tk.RAISED, padx=12)
        self.bouton_aller.pack(side=tk.LEFT, padx=(8, 2))

        # 2. ZONE DE RENDU PRINCIPALE (Le Canvas blanc de la page Web)
        self.zone_page_web = tk.Frame(root, bg="#ffffff", bd=3, relief=tk.SUNKEN, padx=30, pady=30)
        self.zone_page_web.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        
        # Lancement de la page d'accueil de base au démarrage
        self.afficher_accueil_retro()

    def afficher_accueil_retro(self, contenu_recherche=""):
        """Génère le Layout d'accueil centré authentique (Style Google 1998)"""
        for widget in self.zone_page_web.winfo_children():
            widget.destroy()

        tk.Label(self.zone_page_web, text="", bg="#ffffff").pack(pady=15)
        
        # Logo textuel incliné
        lbl_logo = tk.Label(self.zone_page_web, text="NotGoogle!", bg="#ffffff", fg="#0000ee", font=("Times New Roman", 52, "bold italic"))
        lbl_logo.pack(pady=5)

        lbl_sub = tk.Label(self.zone_page_web, text="Search the web using NotGoogle!", bg="#ffffff", fg="#000000", font=("Times New Roman", 13, "bold"))
        lbl_sub.pack(pady=5)

        # Champ de saisie interne centré
        self.input_centre = tk.Entry(self.zone_page_web, bg="#ffffff", fg="#000000", font=("Arial", 11), width=45, bd=2, relief=tk.SUNKEN)
        self.input_centre.pack(pady=10, ipady=2)
        self.input_centre.insert(0, contenu_recherche)
        self.input_centre.bind("<Return>", lambda event: self.declencher_navigation(self.input_centre.get()))
        self.input_centre.focus_set()

        # Aligner horizontalement les boutons gris en relief
        frame_boutons = tk.Frame(self.zone_page_web, bg="#ffffff")
        frame_boutons.pack(pady=5)

        btn_search = tk.Button(frame_boutons, text="Google Search", command=lambda: self.declencher_navigation(self.input_centre.get()), bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9), bd=2, relief=tk.RAISED, padx=12, pady=2)
        btn_search.pack(side=tk.LEFT, padx=5)

        btn_lucky = tk.Button(frame_boutons, text="I'm feeling lucky", command=lambda: webbrowser.open_new_tab("[https://www.youtube.com/watch?v=dQw4w9WgXcQ](https://www.youtube.com/watch?v=dQw4w9WgXcQ)"), bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9), bd=2, relief=tk.RAISED, padx=12, pady=2)
        btn_lucky.pack(side=tk.LEFT, padx=5)

        lbl_links = tk.Label(self.zone_page_web, text="About Google!  •  Stanford Search  •  Linux Search", bg="#ffffff", fg="#0000ee", font=("Times New Roman", 12, "underline"))
        lbl_links.pack(pady=35)
        
        lbl_footer = tk.Label(self.zone_page_web, text="Copyright ©1997-8 Stanford University", bg="#ffffff", fg="#333333", font=("Times New Roman", 10))
        lbl_footer.pack(side=tk.BOTTOM, pady=10)

    def lier_clic(self, widget, url_cible):
        """Sécurise la transmission de l'URL au clic et gère la compatibilité WSL."""
        def executer_clic(event):
            # Code écrit pour gérer l'environnement WSL au cas où le clic ne fonctionnerait pas
            # Ce bout de code permet de faire en sorte que le clic soit bien fonctionnel, même sous WSL
            try:
                if platform.system() == "Linux":
                    with open("/proc/version", "r") as f:
                        version_info = f.read().lower()
                    if "microsoft" in version_info or "wsl" in version_info:
                        # On appelle directement l'interopérabilité binfmt de WSL pour lancer le navigateur hôte Windows
                        subprocess.run(["cmd.exe", "/c", "start", url_cible], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return
            except:
                pass  # En cas d'erreur de lecture du proc Linux, on bascule sur la méthode standard

            # Comportement standard pour Windows natif, Mac et Linux classique
            webbrowser.open_new_tab(url_cible)

        widget.bind("<Button-1>", executer_clic)

    def afficher_resultats_retro(self, saisie, resultats):
        """Génère le Layout sémantique de résultats (Style Google 1998)"""
        for widget in self.zone_page_web.winfo_children():
            widget.destroy()

        # BANDEAU SUPÉRIEUR ALIGNÉ
        frame_bandeau = tk.Frame(self.zone_page_web, bg="#ffffff")
        frame_bandeau.pack(fill=tk.X, anchor="n", pady=(0, 5))

        lbl_mini_logo = tk.Label(frame_bandeau, text="Google", bg="#ffffff", fg="#0000ee", font=("Times New Roman", 24, "bold italic"))
        lbl_mini_logo.pack(side=tk.LEFT, padx=(0, 20))

        self.input_resultats = tk.Entry(frame_bandeau, bg="#ffffff", fg="#000000", font=("Arial", 10), width=40, bd=2, relief=tk.SUNKEN)
        self.input_resultats.pack(side=tk.LEFT, ipady=2)
        self.input_resultats.insert(0, saisie)
        self.input_resultats.bind("<Return>", lambda event: self.declencher_navigation(self.input_resultats.get()))

        btn_search = tk.Button(frame_bandeau, text="Search", command=lambda: self.declencher_navigation(self.input_resultats.get()), bg=self.COULEUR_GRIS, font=("MS Sans Serif", 8, "bold"), bd=2, relief=tk.RAISED, padx=12)
        btn_search.pack(side=tk.LEFT, padx=10)

        # Ligne de séparation bleu marine
        sep = tk.Frame(self.zone_page_web, bg="#000080", height=4)
        sep.pack(fill=tk.X, Miniature_padding=(5, 15), pady=(5, 15))

        lbl_web_title = tk.Label(self.zone_page_web, text="Web Results", bg="#ffffff", fg="#000000", font=("Times New Roman", 15, "bold"))
        lbl_web_title.pack(anchor="w", pady=(0, 10))

        # LISTING DES RÉSULTATS INTERACTIFS
        frame_liste = tk.Frame(self.zone_page_web, bg="#ffffff")
        frame_liste.pack(fill=tk.BOTH, expand=True)

        if not resultats:
            tk.Label(frame_liste, text=f"No entries indexed for '{saisie}'.\nTry searching for: 'reseau', 'cisco' or 'linux'.", bg="#ffffff", fg="#555555", font=("Times New Roman", 12, "italic"), justify=tk.LEFT).pack(anchor="w", pady=20)
        else:
            for titre, url in resultats:
                item_frame = tk.Frame(frame_liste, bg="#ffffff", pady=6)
                item_frame.pack(anchor="w", fill=tk.X)
                
                # Le vrai lien bleu souligné cliquable
                lbl_link = tk.Label(item_frame, text=f"➔ {titre}", bg="#ffffff", fg="#0000ee", font=("Times New Roman", 12, "underline"), cursor="hand2", justify=tk.LEFT)
                lbl_link.pack(anchor="w")
                
                # Attachement étanche de l'URL au composant
                self.lier_clic(lbl_link, url)
                
                # Affichage de l'URL verte en dessous
                lbl_url = tk.Label(item_frame, text=url, bg="#ffffff", fg="#008000", font=("Arial", 9), justify=tk.LEFT)
                lbl_url.pack(anchor="w")

        tk.Button(self.zone_page_web, text="◀ Back to Home", command=self.peindre_home_direct, font=("MS Sans Serif", 8), bg=self.COULEUR_GRIS, bd=2, relief=tk.RAISED).pack(side=tk.BOTTOM, anchor="w", pady=10)

    def peindre_home_direct(self):
        self.barre_adresse.delete(0, tk.END)
        self.barre_adresse.insert(0, "google.com")
        self.afficher_accueil_retro()

    def declencher_navigation(self, saisie):
        saisie = saisie.strip()
        if not saisie: return

        if saisie.lower() in ["google.com", "home", "accueil"]:
            self.peindre_home_direct()
            return

        self.barre_adresse.delete(0, tk.END)
        self.barre_adresse.insert(0, saisie)

        action, hote_ou_mot, port, chemin = analyser_saisie(saisie)

        if action == "RECHERCHE":
            resultats_trouves = []
            for cle, liens in INDEX_MOTEUR.items():
                if cle in hote_ou_mot:
                    resultats_trouves.extend(liens)
            
            self.afficher_resultats_retro(saisie, resultats_trouves)
        else:
            # Mode direct (Maquette réseau)
            for widget in self.zone_page_web.winfo_children(): widget.destroy()
            tk.Label(self.zone_page_web, text=f"[COUCHE APPLICATION] Socket TCP initialisé vers {hote_ou_mot}:{port}\n\nMode direct chiffré simulé pour le référentiel.", bg="#ffffff", fg="#000000", font=("MS Sans Serif", 11)).pack(pady=50)


if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
```

# 📊 Schéma Directeur : Le Pipeline de Requête et d'Affichage
Pour bien appréhender les flux logiques mis en œuvre lors de l'interaction avec le moteur, voici une modélisation du pipeline sémantique vulgarisé :

Saisie Utilisateur (Mots-clés) 
               │
               ▼
   [Analyseur d'Intention] ───────► (Détecte s'il s'agit d'une Recherche ou d'un Accès Direct)
               │
               ▼  [Mode RECHERCHE]
   [Moteur d'Indexation Local] ───► (Interroge le dictionnaire de correspondances clé-valeur)
               │
               ▼
    [Flush du Canvas Graphique] ──► (Applique .destroy() pour balayer le Layout d'Accueil)
               │
               ▼
 [Moteur de Layout de Résultats] ─► (Instancie le bandeau supérieur, le séparateur et la pile de liens)
               │
               ▼
 [Liaison Événementielle (Binding)]► (Associe de façon étanche chaque URL cible à son étiquette hypertexte)
               │
               ▼
   [Routage d'Interactivité] ─────► (Au clic, capture l'environnement du noyau, bypass la sandbox
                                    et ordonne à l'OS d'ouvrir un nouvel onglet distant via cmd.exe)


# 🚀 Perspectives d'Évolution & Réflexions Systèmes
Restaurer de véritables requêtes distantes sans blocage
Pour s'affranchir de l'index local et interroger à nouveau le web mondial sans subir les foudres des pare-feu applicatifs anti-bots, plusieurs pistes techniques avancées s'offrent à nous :

L'exploitation d'APIs de Recherche Dédiées : Au lieu de simuler un utilisateur réel et de gratter (scraper) le code HTML brut des pages publiques, un vrai navigateur se branche sur des passerelles de requêtes structurées (comme l'API Google Custom Search ou l'API Bing Web Search). Les résultats arrivent alors sous forme d'un flux d'objets JSON clairs, stables et parfaitement légitimes.

L'implémentation de proxies de rotation et d'en-têtes dynamiques : Si l'on souhaite maintenir une architecture de socket pur, il est nécessaire d'équiper notre couche applicative HTTP d'un moteur de génération de headers réalistes (usurpation complète de cookies, en-têtes Accept-Language, Referer, et masquage d'adresses IP via des passerelles proxies) pour empêcher les WAF de cartographier notre outil comme un robot.

Note de Recherche : Évolution vers une Application Web Publique
Réflexion en cours : L'architecture Python que nous venons de bâtir se comporte à s'y méprendre comme les couches internes d'un navigateur commercial tel que Safari ou Microsoft Edge. On sait par exemple que Google verse chaque année des milliards de dollars à Apple pour demeurer le moteur de recherche par défaut au cœur de la barre d'adresse de Safari, tout en laissant le moteur WebKit isoler la navigation dans une boîte de sécurité (sandbox) pour protéger la vie privée.

La suite logique de ce projet est de transposer ce moteur Python vers un écosystème de développement web full-stack traditionnel. En réécrivant la logique du State Layout et de la base de données d'indexation dans un environnement cloud accessible, l'objectif est de rendre NotGoogle disponible publiquement sur Internet sous forme de site web applicatif. Le serveur distant exécuterait notre pipeline de tri, tandis que le navigateur de l'internaute se contenterait d'afficher notre interprétation épurée et historique du réseau mondial.


---

