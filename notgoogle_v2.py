import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox
from tkinter import scrolledtext
from html.parser import HTMLParser
import webbrowser    # Pour ouvrir les liens cliquables dans un onglet système
import platform      # Pour détecter l'OS sous-jacent (Linux, Windows...)
import subprocess    # Pour exécuter des commandes système (indispensable pour WSL)
import json          # NOUVEAUTÉ : Pour analyser l'arborescence des réponses JSON
import mysql.connector # NOUVEAUTÉ : Connexion au serveur de BDD MySQL de votre TP

# ─── INITIALISATION AUTOMATIQUE DE LA BDD ET DE LA TABLE MYSQL ───
try:
    # Connexion initiale sans spécifier de base pour pouvoir la créer si inexistante
    conn_init = mysql.connector.connect(host="localhost", user="root", password="root")
    cursor_init = conn_init.cursor()
    cursor_init.execute("CREATE DATABASE IF NOT EXISTS notgoogle_results_research")
    conn_init.close()

    # Connexion applicative opérationnelle
    db_conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="root",
        database="notgoogle_results_research"
    )
    db_cursor = db_conn.cursor()
    # Création de la table de stockage de l'index de recherche local
    db_cursor.execute("""
        CREATE TABLE IF NOT EXISTS resultats (
            id INT AUTO_INCREMENT PRIMARY KEY,
            mot_cle VARCHAR(255) NOT NULL,
            titre VARCHAR(255) NOT NULL,
            url VARCHAR(500) NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)
    db_conn.commit()
except Exception as e:
    print(f"⚠️ Mode dégradé : Serveur MySQL injoignable ({e}). Le script utilisera INDEX_MOTEUR.")
    db_conn = None

# ─── INDEX LOCAL DE NOTGOOGLE (Base de données interne du moteur) ───
INDEX_MOTEUR = {
    "reseau": [
        ("Définition Réseau Informatique — Wikipédia", "https://fr.wikipedia.org/wiki/Réseau_informatique"),
        ("BUT Réseaux et Télécommunications — IUT de Béthune", "https://iut-bethune.univ-artois.fr/type-de-formation/reseaux-et-telecommunications/"),
        ("Cisco Networking Academy — Formations Certifiantes", "https://www.netacad.com")
    ],
    "cisco": [
        ("Aide-mémoire Commandes Cisco IOS - Configuration", "https://www.cisco.com"),
        ("Routage Statique et Dynamique OSPF sur Routeur Cisco", "https://fr.wikipedia.org/wiki/Open_Shortest_Path_First")
    ]
}

def analyser_saisie(saisie):
    saisie = saisie.strip()
    saisie = saisie.replace("http://", "").replace("https://", "")

    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov", ".io", ".info"]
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
        requete_encodee = urllib.parse.quote_plus(saisie)
        # ─── UTILISATION DE TON WORKER COMME PASSERELLE ANTI-BLOCAGE UNIVERSELLE ───
        # /!\ REMPLACE TOI-MÊME L'HÔTE CI-DESSOUS PAR LA VÉRITABLE URL DE TON WORKER (SANS LE HTTPS://)
        hote = "ton-worker.ton-nom.workers.dev" 
        chemin = f"/?q={requete_encodee}"
        return "RECHERCHE", hote, 443, chemin

# ─── CONFIGURATION DYNAMIQUE DES PROXYS (ÉTAT GLOBAL) ───
PROXY_HTTP_HOST = "cache-etu.univ-artois.fr"  # Valeur par défaut configurée pour ton IUT
PROXY_HTTP_PORT = "3128"
PROXY_HTTPS_HOST = ""
PROXY_HTTPS_PORT = "3128"
PROXY_SAME_FOR_BOTH = True

def recuperer_page(hote, port, chemin):
    global PROXY_HTTP_HOST, PROXY_HTTP_PORT, PROXY_HTTPS_HOST, PROXY_HTTPS_PORT, PROXY_SAME_FOR_BOTH
    
    # Sélection adaptative du proxy selon le type de flux (HTTP: 80 / HTTPS: 443)
    if port == 443:
        p_host = PROXY_HTTP_HOST if PROXY_SAME_FOR_BOTH else PROXY_HTTPS_HOST
        p_port = PROXY_HTTP_PORT if PROXY_SAME_FOR_BOTH else PROXY_HTTPS_PORT
    else:
        p_host = PROXY_HTTP_HOST
        p_port = PROXY_HTTP_PORT

    # NETTOYAGE SÉCURISÉ : Élimine "http://" ou "https://" si saisi par inadvertance
    if p_host:
        p_host = p_host.replace("http://", "").replace("https://", "").split("/")[0]

    try:
        sock_standard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_standard.settimeout(5.0)

        # Scénario A : Routage sous l'infrastructure Proxy de l'IUT
        if p_host and p_port:
            sock_standard.connect((p_host, int(p_port)))
            
            # Trame CONNECT standard pour l'établissement du tunnel aveugle
            requete_tunnel = f"CONNECT {hote}:{port} HTTP/1.1\r\nHost: {hote}:{port}\r\n\r\n"
            sock_standard.send(requete_tunnel.encode('utf-8'))
            
            # CORRECTIF BLINDÉ : Traitement de la réponse sans IndexError
            reponse_proxy = sock_standard.recv(4096).decode('utf-8', errors='ignore')
            lignes_proxy = reponse_proxy.split("\r\n")
            ligne_statut = lignes_proxy[0] if lignes_proxy else ""
            
            if "200" not in ligne_statut:
                return f"Erreur Tunnel Proxy : Connexion refusée par le relais ({ligne_statut})"
            
            if port == 443:
                contexte_ssl = ssl.create_default_context()
                contexte_ssl.check_hostname = False
                contexte_ssl.verify_mode = ssl.CERT_NONE
                s = contexte_ssl.wrap_socket(sock_standard, server_hostname=hote)
            else:
                s = sock_standard
        
        # Scénario B : Connexion directe (Hors de l'IUT / Réseau domestique)
        else:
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
            f"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36\r\n"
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


# ─── PARSEUR LÉXICAL UNIVERSEL (Analyse de l'arborescence DOM) ───
class RobustWebParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.results = []
        self.current_link = None
        self.current_text = ""

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs_dict = dict(attrs)
            href = attrs_dict.get("href", "")
            
            # Extraction universelle de l'URL finale cachée dans la redirection sans se soucier de la classe CSS
            if "uddg=" in href:
                try:
                    url_part = href.split("uddg=")[1].split("&")[0]
                    url = urllib.parse.unquote(url_part)
                    if url.startswith("http") and "duckduckgo.com" not in url:
                        self.current_link = url
                        self.current_text = ""
                except:
                    pass
            elif href.startswith("http") and "duckduckgo.com" not in href:
                self.current_link = href
                self.current_text = ""

    def handle_data(self, data):
        if self.current_link:
            self.current_text += data

    def handle_endtag(self, tag):
        if tag == "a" and self.current_link:
            title = self.current_text.strip()
            # Nettoyage des liens système et des doublons d'affichage vert
            exclusions = ("next", "previous", "plus", "images", "vidéos", "actualités", "settings", "paramètres")
            if title and not title.lower().startswith(exclusions):
                if not (title.startswith("http") or title.startswith("www.")):
                    self.results.append((title, self.current_link))
            self.current_link = None

def extraire_liens_duckduckgo(html):
    parseur = RobustWebParser()
    parseur.feed(html)
    
    # Élimination des doublons d'URLs pour conserver un affichage net
    resultats_uniques = []
    urls_vues = set()
    for titre, url in parseur.results:
        if url not in urls_vues:
            urls_vues.add(url)
            resultats_uniques.append((titre, url))
    return resultats_uniques


def moteur_de_rendu_direct_textuel(html):
    rendu = ""
    dans_balise = False
    balise_courante = ""
    ignorer = False
    
    i = 0
    while i < len(html):
        char = html[i]
        if char == "<":
            dans_balise = True
            balise_courante = ""
        elif char == ">":
            dans_balise = False
            b_net = balise_courante.lower().strip()
            if b_net.startswith("script") or b_net.startswith("style"):
                ignorer = True
            elif b_net == "/script" or b_net == "/style":
                ignorer = False
            elif not ignorer and (b_net.startswith("p") or b_net == "/p" or b_net.startswith("h") or b_net.startswith("tr")):
                rendu += "\n"
        elif not dans_balise and not ignorer:
            if char not in ['\t', '\r']:
                rendu += char
        i += 1
    return "\n".join([l.strip() for l in rendu.split("\n") if l.strip()])


class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("NotGoogle — Le Navigateur Interactif Rétro (v2)")
        self.root.geometry("950x650")
        
        self.COULEUR_GRIS = "#d4d0c8"
        self.root.configure(bg=self.COULEUR_GRIS)

        # Barre d'outils supérieure
        self.barre_outils = tk.Frame(root, bg=self.COULEUR_GRIS, bd=2, relief=tk.GROOVE, padx=6, pady=6)
        self.barre_outils.pack(fill=tk.X, padx=2, pady=2)

        self.label_url = tk.Label(self.barre_outils, text="🌐 URL / Recherche :", bg=self.COULEUR_GRIS, fg="#000000", font=("MS Sans Serif", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(2, 8))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#ffffff", fg="#000000", font=("MS Sans Serif", 10), bd=2, relief=tk.SUNKEN)
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, ipady=2)
        self.barre_adresse.insert(0, "google.com")
        self.barre_adresse.bind("<Return>", lambda event: self.declencher_navigation(self.barre_adresse.get()))

        # Bouton d'accès aux Réglages Proxy (Icône Engrenage)
        self.bouton_settings = tk.Button(self.barre_outils, text="⚙️", command=self.toggle_settings, bg=self.COULEUR_GRIS, font=("Arial", 10, "bold"), bd=2, relief=tk.RAISED, padx=6)
        self.bouton_settings.pack(side=tk.LEFT, padx=(6, 2))

        # ─── CADRE DE CONFIGURATION DES PROXYS INTERNES ───
        self.frame_settings = tk.Frame(root, bg=self.COULEUR_GRIS, bd=2, relief=tk.GROOVE, padx=10, pady=6)
        
        # Ligne Proxy HTTP
        tk.Label(self.frame_settings, text="Proxy HTTP :", bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9, "bold")).grid(row=0, column=0, sticky="w", padx=2)
        self.entry_proxy_http = tk.Entry(self.frame_settings, width=24, bg="#ffffff", fg="#000000")
        self.entry_proxy_http.grid(row=0, column=1, padx=4, pady=2)
        self.entry_proxy_http.insert(0, "cache-etu.univ-artois.fr")
        
        tk.Label(self.frame_settings, text="Port :", bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9)).grid(row=0, column=2, padx=2)
        self.entry_port_http = tk.Entry(self.frame_settings, width=6, bg="#ffffff", fg="#000000")
        self.entry_port_http.grid(row=0, column=3, padx=4, pady=2)
        self.entry_port_http.insert(0, "3128")

        # Case à cocher : Utilisation symétrique pour HTTPS
        self.var_same_proxy = tk.BooleanVar(value=True)
        self.chk_same = tk.Checkbutton(self.frame_settings, text="Utiliser également pour HTTPS", variable=self.var_same_proxy, command=self.refresh_https_visibility, bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9))
        self.chk_same.grid(row=0, column=4, columnspan=2, padx=12, sticky="w")

        # Ligne Proxy HTTPS
        self.lbl_https_host = tk.Label(self.frame_settings, text="Proxy HTTPS :", bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9, "bold"))
        self.lbl_https_host.grid(row=1, column=0, sticky="w", padx=2)
        self.entry_proxy_https = tk.Entry(self.frame_settings, width=24, bg="#ffffff", fg="#000000")
        self.entry_proxy_https.grid(row=1, column=1, padx=4, pady=2)
        
        self.lbl_https_port = tk.Label(self.frame_settings, text="Port :", bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9))
        self.lbl_https_port.grid(row=1, column=2, padx=2)
        self.entry_port_https = tk.Entry(self.frame_settings, width=6, bg="#ffffff", fg="#000000")
        self.entry_port_https.grid(row=1, column=3, padx=4, pady=2)
        self.entry_port_https.insert(0, "3128")
        
        # Bouton d'application
        self.btn_apply = tk.Button(self.frame_settings, text="Appliquer", command=self.appliquer_proxys, bg=self.COULEUR_GRIS, font=("MS Sans Serif", 8, "bold"), bd=2, relief=tk.RAISED)
        self.btn_apply.grid(row=1, column=4, padx=12, pady=2, sticky="w")

        self.settings_visible = False
        self.refresh_https_visibility()

        # Zone d'affichage
        self.zone_page_web = tk.Frame(root, bg="#ffffff", bd=3, relief=tk.SUNKEN, padx=20, pady=20)
        self.zone_page_web.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        
        self.afficher_accueil_retro()

    def toggle_settings(self):
        """Affiche ou masque le volet de configuration des serveurs mandataires."""
        if self.settings_visible:
            self.frame_settings.pack_forget()
            self.settings_visible = False
        else:
            self.frame_settings.pack(fill=tk.X, padx=2, pady=2, before=self.zone_page_web)
            self.settings_visible = True

    def refresh_https_visibility(self):
        """Ajuste dynamiquement la visibilité des champs HTTPS selon la case à cocher."""
        if self.var_same_proxy.get():
            self.lbl_https_host.grid_remove()
            self.entry_proxy_https.grid_remove()
            self.lbl_https_port.grid_remove()
            self.entry_port_https.grid_remove()
        else:
            self.lbl_https_host.grid()
            self.entry_proxy_https.grid()
            self.lbl_https_port.grid()
            self.entry_port_https.grid()

    def appliquer_proxys(self):
        """Sauvegarde les saisies de l'interface dans l'état global du moteur réseau."""
        global PROXY_HTTP_HOST, PROXY_HTTP_PORT, PROXY_HTTPS_HOST, PROXY_HTTPS_PORT, PROXY_SAME_FOR_BOTH
        PROXY_HTTP_HOST = self.entry_proxy_http.get().strip()
        PROXY_HTTP_PORT = self.entry_port_http.get().strip()
        PROXY_SAME_FOR_BOTH = self.var_same_proxy.get()
        PROXY_HTTPS_HOST = self.entry_proxy_https.get().strip()
        PROXY_HTTPS_PORT = self.entry_port_https.get().strip()
        messagebox.showinfo("NotGoogle Configuration", "Paramètres réseau mis à jour avec succès !")

    def afficher_accueil_retro(self, contenu_recherche=""):
        for widget in self.zone_page_web.winfo_children():
            widget.destroy()

        tk.Label(self.zone_page_web, text="", bg="#ffffff").pack(pady=15)
        
        lbl_logo = tk.Label(self.zone_page_web, text="NotGoogle!", bg="#ffffff", fg="#0000ee", font=("Times New Roman", 52, "bold italic"))
        lbl_logo.pack(pady=5)

        lbl_sub = tk.Label(self.zone_page_web, text="Search the web using NotGoogle!", bg="#ffffff", fg="#000000", font=("Times New Roman", 13, "bold"))
        lbl_sub.pack(pady=5)

        self.input_centre = tk.Entry(self.zone_page_web, bg="#ffffff", fg="#000000", font=("Arial", 11), width=45, bd=2, relief=tk.SUNKEN)
        self.input_centre.pack(pady=10, ipady=2)
        self.input_centre.insert(0, contenu_recherche)
        self.input_centre.bind("<Return>", lambda event: self.declencher_navigation(self.input_centre.get()))
        self.input_centre.focus_set()

        frame_boutons = tk.Frame(self.zone_page_web, bg="#ffffff")
        frame_boutons.pack(pady=5)

        btn_search = tk.Button(frame_boutons, text="Google Search", command=lambda: self.declencher_navigation(self.input_centre.get()), bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9), bd=2, relief=tk.RAISED, padx=12, pady=2)
        btn_search.pack(side=tk.LEFT, padx=5)

        btn_lucky = tk.Button(frame_boutons, text="I'm feeling lucky", command=lambda: webbrowser.open_new_tab("https://www.youtube.com/watch?v=dQw4w9WgXcQ"), bg=self.COULEUR_GRIS, font=("MS Sans Serif", 9), bd=2, relief=tk.RAISED, padx=12, pady=2)
        btn_lucky.pack(side=tk.LEFT, padx=5)

        lbl_links = tk.Label(self.zone_page_web, text="About Google!  •  Stanford Search  •  Linux Search", bg="#ffffff", fg="#0000ee", font=("Times New Roman", 12, "underline"))
        lbl_links.pack(pady=35)
        
        lbl_footer = tk.Label(self.zone_page_web, text="Copyright ©1997-8 Stanford University", bg="#ffffff", fg="#333333", font=("Times New Roman", 10))
        lbl_footer.pack(side=tk.BOTTOM, pady=10)

    def afficher_resultats_retro(self, saisie, resultats, source_info):
        for widget in self.zone_page_web.winfo_children():
            widget.destroy()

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

        sep = tk.Frame(self.zone_page_web, bg="#000080", height=4)
        sep.pack(fill=tk.X, pady=(5, 10))

        lbl_source = tk.Label(self.zone_page_web, text=f"Index Data Source: {source_info}", bg="#ffffff", fg="#000080", font=("MS Sans Serif", 8, "italic"))
        lbl_source.pack(anchor="w")

        txt_render = scrolledtext.ScrolledText(self.zone_page_web, bg="#ffffff", fg="#000000", font=("Times New Roman", 12), wrap=tk.WORD, bd=0, highlightthickness=0)
        txt_render.pack(fill=tk.BOTH, expand=True, pady=10)

        txt_render.tag_config("title_header", font=("Times New Roman", 15, "bold"), foreground="#000000")
        txt_render.tag_config("lien_style", font=("Times New Roman", 12, "underline"), foreground="#0000ee")
        txt_render.tag_config("url_style", font=("Arial", 9), foreground="#008000")

        txt_render.insert(tk.END, "Web Results\n", "title_header")
        txt_render.insert(tk.END, "─"*60 + "\n\n")

        if not resultats:
            txt_render.insert(tk.END, f"No entries found on the live web matching '{saisie}'.\nTry checking your syntax or search query terms.\n", "title_header")
        else:
            # Fonction locale étanche pour intercepter et forcer l'ouverture du lien sous WSL
            def ouvrir_lien_wsl(url_cible):
                try:
                    if platform.system() == "Linux":
                        with open("/proc/version", "r") as f:
                            version_info = f.read().lower()
                        if "microsoft" in version_info or "wsl" in version_info:
                            subprocess.run(["cmd.exe", "/c", "start", url_cible], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            return
                except:
                    pass
                webbrowser.open_new_tab(url_cible)

            for idx, (titre, url) in enumerate(resultats[:12]):
                tag_id = f"link_{idx}"
                
                # Rendu sémantique stable du lien et de l'URL verte
                txt_render.insert(tk.END, f"➔ {titre}\n", ("lien_style", tag_id))
                txt_render.insert(tk.END, f"{url}\n\n", "url_style")
                
                # Gestion universelle du curseur "hand2" via survol (évite l'erreur Tcl)
                txt_render.tag_bind(tag_id, "<Enter>", lambda e: txt_render.config(cursor="hand2"))
                txt_render.tag_bind(tag_id, "<Leave>", lambda e: txt_render.config(cursor=""))
                
                # Liaison de l'événement de clic modifiée pour appeler la routine WSL
                txt_render.tag_bind(tag_id, "<Button-1>", lambda event, target=url: ouvrir_lien_wsl(target))

    def afficher_page_directe(self, hote, texte_page):
        for widget in self.zone_page_web.winfo_children():
            widget.destroy()

        lbl_titre_site = tk.Label(self.zone_page_web, text=f"🌐 Rendu Sémantique Brut de : {hote}", bg="#ffffff", fg="#000000", font=("Times New Roman", 14, "bold"))
        lbl_titre_site.pack(anchor="w", pady=(0, 10))

        zone_texte = scrolledtext.ScrolledText(self.zone_page_web, bg="#ffffff", fg="#000000", font=("Times New Roman", 11), wrap=tk.WORD, bd=2, relief=tk.SUNKEN, padx=10, pady=10)
        zone_texte.pack(fill=tk.BOTH, expand=True)
        zone_texte.insert(tk.END, texte_page)
        zone_texte.config(state=tk.DISABLED)

        tk.Button(self.zone_page_web, text="◀ Back to Home", command=self.peindre_home_direct, font=("MS Sans Serif", 8), bg=self.COULEUR_GRIS, bd=2, relief=tk.RAISED).pack(side=tk.BOTTOM, anchor="w", pady=10)

    def peindre_home_direct(self):
        self.barre_adresse.delete(0, tk.END)
        self.barre_adresse.insert(0, "google.com")
        self.afficher_accueil_retro()

    def declencher_navigation(self, saisie):
        import json # Importation du décodeur JSON standard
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
            mot_recherche = saisie.lower() # Sauvegarde de la recherche brute en minuscules
            source_info = "LIVE_WIKIPEDIA_API (fr.wikipedia.org)"
            
            # 1. ÉTAPE Cache Local : On vérifie dans l'INDEX_MOTEUR codé en dur
            for cle, liens in INDEX_MOTEUR.items():
                if cle in mot_recherche:
                    resultats_trouves.extend(liens)
                    source_info = "LOCAL_CACHE_INDEX (Fast-match)"
            
            # 2. ÉTAPE Cache Persistant : Si absent, on fouille dans la base de données MySQL
            if not resultats_trouves and db_conn is not None:
                try:
                    db_cursor.execute("SELECT titre, url FROM resultats WHERE LOWER(mot_cle) = %s", (mot_recherche,))
                    rows = db_cursor.fetchall()
                    if rows:
                        resultats_trouves = rows
                        source_info = "LOCAL_MYSQL_DATABASE (Persistent Cache)"
                except Exception as e:
                    print(f"⚠️ Erreur lecture MySQL : {e}")

            # 3. ÉTAPE Live Server Fetch : Si aucune correspondance, requête réseau via socket TCP/TLS
            # JALON 3 : Établissement du socket TLS vers ton Worker Cloudflare (JSON Microservice + Unchunker Pipeline)
            if not resultats_trouves:
                for widget in self.zone_page_web.winfo_children(): widget.destroy()
                lbl_load = tk.Label(self.zone_page_web, text=f"[*] Saisie inconnue dans les index.\nConnexion via le proxy vers ton API Cloudflare Edge...", bg="#ffffff", fg="#000080", font=("MS Sans Serif", 10, "bold"))
                lbl_load.pack(pady=60)
                self.root.update()
                
                # Appel réseau via le tunnel proxy de l'IUT
                reponse_brute = recuperer_page(hote_ou_mot, port, chemin)
                
                if "Erreur" in reponse_brute:
                    messagebox.showerror("Erreur Réseau / Proxy IUT", reponse_brute)
                    self.peindre_home_direct()
                    return

                entetes, html_pur = separer_http(reponse_brute)
                
                # ─── MOTEUR DE DÉCHUNKAGE SÉMANTIQUE DE COUCHE APPLICATION ───
                if "transfer-encoding: chunked" in entetes.lower():
                    try:
                        corps_nettoye = ""
                        index = 0
                        while index < len(html_pur):
                            fin_taille = html_pur.find("\r\n", index)
                            if fin_taille == -1: break
                            
                            taille_hex = html_pur[index:fin_taille].strip()
                            if not taille_hex: break
                            
                            taille_chunk = int(taille_hex, 16)
                            if taille_chunk == 0: break  # Fin du flux de trames
                            
                            debut_donnees = fin_taille + 2
                            fin_donnees = debut_donnees + taille_chunk
                            corps_nettoye += html_pur[debut_donnees:fin_donnees]
                            index = fin_donnees + 2  # Saut du \r\n terminal de contrôle
                        
                        if corps_nettoye:
                            html_pur = corps_nettoye
                    except Exception as e:
                        print(f"⚠️ Échec du dechunking réseau : {e}")

                try:
                    # Lecture du JSON désormais parfaitement propre et épuré
                    data = json.loads(html_pur.strip())
                    items = data.get("results", [])
                    
                    for item in items:
                        resultats_trouves.append((item["titre"], item["url"]))
                    
                    # Ingestion automatique dans ta table MySQL de ton TP de dev web
                    if resultats_trouves and db_conn is not None:
                        for t, u in resultats_trouves:
                            db_cursor.execute(
                                "INSERT INTO resultats (mot_cle, titre, url) VALUES (%s, %s, %s)",
                                (mot_recherche, t, u)
                            )
                        db_conn.commit()
                except Exception as e:
                    print(f"⚠️ Erreur parsing JSON Worker ou écriture MySQL : {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()