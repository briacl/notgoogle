

import socket
import urllib.parse
import tkinter as tk
from tkinter import messagebox, scrolledtext

def analyser_saisie(saisie):
    saisie = saisie.strip()
    extensions = [".com", ".fr", ".net", ".org", ".edu", ".gov"]
    est_adresse_directe = any(ext in saisie.lower() for ext in extensions) and " " not in saisie

    if est_adresse_directe:
        if "/" in saisie:
            hote, chemin = saisie.split("/", 1)
            chemin = "/" + chemin
        else:
            hote = saisie
            chemin = "/"
        return "DIRECT", hote, 80, chemin
    else:
        requete_encodee = urllib.parse.quote_plus(saisie)
        hote = "html.duckduckgo.com"
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 80, chemin

def recuperer_page(hote, port, chemin):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5.0)
        s.connect((hote, port))

        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: MiniNavigateurGraphique/1.0\r\n"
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
    """Moteur de rendu adapté à l'affichage Tkinter (pas de codes ANSI du terminal)."""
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
        self.root.configure(bg="#1e1e1e")

        # Barre d'outils
        self.barre_outils = tk.Frame(root, bg="#2d2d2d", padx=10, pady=10)
        self.barre_outils.pack(fill=tk.X)

        self.label_url = tk.Label(self.barre_outils, text="🌐 URL / Recherche :", bg="#2d2d2d", fg="#ffffff", font=("Helvetica", 10, "bold"))
        self.label_url.pack(side=tk.LEFT, padx=(0, 10))

        self.barre_adresse = tk.Entry(self.barre_outils, bg="#1e1e1e", fg="#ffffff", insertbackground="white", font=("Helvetica", 11), bd=0, highlightthickness=1, highlightbackground="#555555")
        self.barre_adresse.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, ipady=4)
        self.barre_adresse.insert(0, "wikipedia.org") 
        self.barre_adresse.bind("<Return>", lambda event: self.charger_page())

        self.bouton_aller = tk.Button(self.barre_outils, text="Aller", command=self.charger_page, bg="#007aff", fg="#ffffff", bd=0, font=("Helvetica", 10, "bold"), padx=15, pady=3)
        self.bouton_aller.pack(side=tk.LEFT, padx=(10, 0))

        # Zone d'affichage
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