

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
    
    # Détection adresse directe sans espaces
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
        chemin = f"/html/?q={requete_encodee}"
        return "RECHERCHE", hote, 80, chemin

def recuperer_page(hote, port, chemin):
    """Ouvre un socket TCP et injecte une requête HTTP en texte brut (Port 80)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(5.0)
        s.connect((hote, port))

        # Construction de la trame de couche application (HTTP)
        requete = (
            f"GET {chemin} HTTP/1.1\r\n"
            f"Host: {hote}\r\n"
            f"User-Agent: MiniNavigateurTerminal/1.0\r\n"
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
    """Sépare les en-têtes HTTP de la charge utile (corps HTML)."""
    if "\r\n\r\n" in reponse_complete:
        entetes, corps_html = reponse_complete.split("\r\n\r\n", 1)
        return entetes, corps_html
    return "Pas d'en-têtes valides", reponse_complete

def moteur_de_rendu(html, type_action):
    """Analyse le HTML caractère par caractère et applique des codes couleur ANSI."""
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
                rendu += "\n\033[1;31m[TITRE] " # Rouge et Gras dans le terminal
            elif balise_courante in ["/h1", "/h2", "/h3"]:
                rendu += "\033[0m\n" # Reset style terminal

            if 'class="result__url"' in balise_courante:
                rendu += "\n\033[1;34m[LIEN TROUVÉ] \033[0m" # Bleu pour les liens
        elif dans_balise:
            balise_courante += char
        else:
            if char not in ['\t', '\r']:
                rendu += char
        i += 1

    lignes = [ligne.strip() for ligne in rendu.split("\n") if ligne.strip()]
    return "\n".join(lignes)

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