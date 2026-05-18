# 🌐 Documentation Technique : Architecture Website Serverless — NotGoogle v3

## 🏛️ 1. Synthèse du Paradigme Architectural
La version **NotGoogle v3** rompt définitivement avec le modèle client-serveur classique (qui nécessite l'hébergement continu d'une application Python ou d'une base de données MySQL lourde) au profit d'un écosystème **Jamstack (JavaScript, APIs & Markup)** combiné au **Edge Computing**. 

Cette approche permet d'obtenir une solution résiliente, scalable à l'infini, capable d'interroger la totalité de l'Internet mondial, le tout pour un coût d'infrastructure strictement égal à **0 €**.

---

## 📊 2. Les Trois Composants Centraux

| Composant | Technologie | Rôle & Mécanisme Énergétique |
| :--- | :--- | :--- |
| **Front-End (Rendu)** | HTML5 / CSS3 / Vanilla JS | Intègre la charte graphique historique de Google 98. Le calcul et la peinture des balises sémantiques (*Client-Side Rendering*) sont délégués au processeur du terminal de l'utilisateur. Hébergé à vie sur **Cloudflare Pages**. |
| **Stockage Éphémère / Persistant** | API `window.localStorage` | Base de données locale clé-valeur privée intégrée au navigateur. Évite les requêtes HTTP/HTTPS redondantes vers l'extérieur en mettant en cache les trames de résultats sous forme de chaînes sérialisées JSON. |
| **Passerelle Réseau (Edge Gateway)** | Cloudflare Workers | Script JavaScript asynchrone déployé au plus près de l'utilisateur sur le réseau mondial de serveurs miroir de Cloudflare (CDN). Se charge d'interroger l'index mondial en transitant par les blocs d'adresses IP industrielles de Cloudflare, neutralisant ainsi les CAPTCHAs des pare-feu applicatifs (WAF). |

---

## 🔄 3. Algorithme du Pipeline Logique (Entonnoir de Décision)

Lorsqu'une chaîne textuelle (requête) est soumise par l'utilisateur, l'arborescence Javascript applique un routage en cascade :
1. **Normalisation lexicale** : La chaîne est épurée de ses espaces superflus et convertie en minuscules (`.toLowerCase()`).
2. **Interrogation du Cache synchrone** : Recherche de la clé dans le stockage local du navigateur via `localStorage.getItem(query)`. Si un enregistrement est détecté, les trames JSON sont désérialisées et peintes instantanément à l'écran (latence proche de `0 ms`).
3. **Moissonnage asynchrone (Live Edge Fetch)** : En cas d'absence (*cache miss*), le navigateur émet une requête asynchrone vers l'URL du Cloudflare Worker. Le Worker exécute un découpage structurel du flux HTML global de l'index de DuckDuckGo, extrait les couples (Titre, URL), renvoie un JSON propre, que le navigateur enregistre immédiatement dans son `localStorage` avant de l'afficher.