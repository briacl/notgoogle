import socket        # Sockets réseau TCP
import urllib.parse  # Encodage de la chaîne de recherche
import ssl           # Gestion de la couche de chiffrement de sécurité TLS/HTTPS
import tkinter as tk 
from tkinter import messagebox
import webbrowser    # Pour ouvrir les liens cliquables dans un onglet système
import platform      # NOUVEAUTÉ : Pour détecter l'OS sous-jacent (Linux, Windows...)
import subprocess    # NOUVEAUTÉ : Pour exécuter des commandes système (indispensable pour WSL)

# ─── INDEX LOCAL DE NOTGOOGLE (Base de données interne du moteur) ───
INDEX_MOTEUR = {
    "reseau": [
        ("Définition Réseau Informatique — Wikipédia", "https://fr.wikipedia.org/wiki/Réseau_informatique"),
        ("BUT Réseaux et Télécommunications — IUT de Béthune", "https://iut-bethune.univ-artois.fr/type-de-formation/reseaux-et-telecommunications/"),
        ("Cours Architecture des Réseaux - Modèle OSI et TCP/IP", "https://openclassrooms.com"),
        ("Cisco Networking Academy — Formations Certifiantes", "https://www.netacad.com")
    ],
    "cisco": [
        ("Aide-mémoire Commandes Cisco IOS - Configuration", "https://www.cisco.com"),
        ("Packet Tracer Academic Download — Network Academy", "https://www.netacad.com"),
        ("Routage Statique et Dynamique OSPF sur Routeur Cisco", "https://fr.wikipedia.org/wiki/Open_Shortest_Path_First")
    ],
    "linux": [
        ("Commandes Réseau Linux Indispensables (ip, ss, iptables)", "https://doc.ubuntu-fr.org"),
        ("Passerelle Linux : Configurer le NAT Masquerade", "https://www.kernel.org"),
        ("Debian / Ubuntu Server — Administration Système", "https://www.debian.org")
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


class FenetreNavigateur:
    def __init__(self, root):
        self.root = root
        self.root.title("NotGoogle — Le Moteur de Rendu Rétro 90s")
        self.root.geometry("950x650")
        
        # Thème Gris Industriel Windows 95 global
        self.COULEUR_GRIS = "#d4d0c8"
        self.root.configure(bg=self.COULEUR_GRIS)

        # 1. BARRE D'OUTILS NAVIGATEUR SUPÉRIEURE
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
        
        self.afficher_accueil_retro()

    def afficher_accueil_retro(self, contenu_recherche=""):
        """Génère le Layout d'accueil centré authentique (Votre Image 2)"""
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
        """Génère le Layout sémantique de résultats (Votre Image 1)"""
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
        sep.pack(fill=tk.X, pady=(5, 15))

        lbl_web_title = tk.Label(self.zone_page_web, text="Web Results", bg="#ffffff", fg="#000000", font=("Times New Roman", 15, "bold"))
        lbl_web_title.pack(anchor="w", pady=(0, 10))

        frame_liste = tk.Frame(self.zone_page_web, bg="#ffffff")
        frame_liste.pack(fill=tk.BOTH, expand=True)

        if not resultats:
            tk.Label(frame_liste, text=f"No entries indexed for '{saisie}'.\nTry searching for: 'reseau', 'cisco' or 'linux'.", bg="#ffffff", fg="#555555", font=("Times New Roman", 12, "italic"), justify=tk.LEFT).pack(anchor="w", pady=20)
        else:
            for titre, url in resultats:
                item_frame = tk.Frame(frame_liste, bg="#ffffff", pady=6)
                item_frame.pack(anchor="w", fill=tk.X)
                
                lbl_link = tk.Label(item_frame, text=f"➔ {titre}", bg="#ffffff", fg="#0000ee", font=("Times New Roman", 12, "underline"), cursor="hand2", justify=tk.LEFT)
                lbl_link.pack(anchor="w")
                
                self.lier_clic(lbl_link, url)
                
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
            for widget in self.zone_page_web.winfo_children(): widget.destroy()
            tk.Label(self.zone_page_web, text=f"[COUCHE APPLICATION] Socket TCP initialisé vers {hote_ou_mot}:{port}\n\nMode direct simulé pour le référentiel.", bg="#ffffff", fg="#000000", font=("MS Sans Serif", 11)).pack(pady=50)


if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()