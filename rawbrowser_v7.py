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

        # Zone d'affichage (scrolledtext)
        self.zone_affichage = scrolledtext.ScrolledText(root, bg="#1e1e1e", fg="#ffffff", font=("Helvetica", 11), wrap=tk.WORD, bd=0, padx=20, pady=20)
        self.zone_affichage.pack(fill=tk.BOTH, expand=True)
        
        # ─── CONFIGURATION DES STYLES (SIMULATION MOTEUR DE PEINTURE / CSS) ───
        # Style normal
        self.zone_affichage.tag_config("normal", font=("Helvetica", 11), foreground="#ffffff")
        
        # Style H1 (Grand, Gras, Couleur d'accentuation Apple Blue)
        self.zone_affichage.tag_config("h1", font=("Helvetica", 22, "bold"), foreground="#007aff", spacing1=10, spacing3=10)
        
        # Style H2 (Moyen, Gras, Blanc brillant)
        self.zone_affichage.tag_config("h2", font=("Helvetica", 15, "bold"), foreground="#ffffff", spacing1=8, spacing3=8)
        
        # Style Lien (Bleu souligné, typique du web)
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

        elements_a_afficher = moteur_de_rendu_graphique(html_pur, action)
        self.zone_affichage.delete('1.0', tk.END)
        
        # En-tête informatif réseau style BUT R&T
        recap = f"[INTENTION: {action} | COUCHE TRANSPORT: TCP + TLS | PORT ACCÈS: {port}]\n"
        recap += "="*75 + "\n\n"
        self.zone_affichage.insert(tk.END, recap, "normal")
        
        # Phase de "Painting" : On insère chaque bloc de texte avec son tag de style associé
        for texte, style in elements_a_afficher:
            self.zone_affichage.insert(tk.END, texte, style)

if __name__ == "__main__":
    root = tk.Tk()
    app = FenetreNavigateur(root)
    root.mainloop()
