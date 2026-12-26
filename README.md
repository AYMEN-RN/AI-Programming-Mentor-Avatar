# Project H - Task 4: AI Programming Mentor Avatar

## Étudiant 4 — Avatar 3D et interface interactive

### Objectif
Créer l'avatar mentor animé avec Three.js, développer l'éditeur de code et la désignation des lignes concernées, ajouter la synthèse vocale, les gestes et l'affichage des résultats des tests.

### Responsabilités
1. **Avatar 3D interactif** - Personnage virtuel animé avec expressions faciales
2. **Éditeur/Visualiseur de code** - Interface pour afficher et mettre en évidence les lignes de code
3. **Synthèse vocale (TTS)** - Synchronisation labiale (lip-sync) avec les explications
4. **Gestes et animations** - Mouvements contextuels pour désigner les erreurs
5. **Affichage des résultats** - Visualisation des tests pytest exécutés

### Technologies utilisées
- **Three.js + three-vrm** - Rendu 3D et animation de l'avatar
- **Web Speech API / Piper TTS** - Synthèse vocale
- **Rhubarb Lip Sync** - Synchronisation labiale
- **React** - Interface utilisateur
- **Monaco Editor / CodeMirror** - Éditeur de code
- **WebSocket** - Communication temps réel avec le backend

### Durée estimée
12 à 16 heures

### Dépendances
Commence après l'étudiant 3 en se basant sur son travail (Backend FastAPI, API d'analyse de code et tests)

---

## Structure du projet

```
AI_Project_Task4/
├── public/
│   ├── models/          # Modèles 3D VRM
│   └── audio/           # Fichiers audio TTS
├── src/
│   ├── components/
│   │   ├── Avatar3D/    # Composant avatar Three.js
│   │   ├── CodeEditor/  # Éditeur de code
│   │   ├── TestResults/ # Affichage des résultats
│   │   └── VoiceSystem/ # Système de synthèse vocale
│   ├── utils/
│   │   ├── animation.js # Utilitaires d'animation
│   │   └── lipsync.js   # Synchronisation labiale
│   ├── App.jsx          # Application principale
│   └── main.jsx         # Point d'entrée
├── package.json
└── README.md
```

## Installation et démarrage

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

## Architecture Technique

### Stack Technology
- **Vite** - Build tool et dev server rapide
- **React 18** - Framework UI
- **Three.js** - Rendu 3D de l'avatar
- **@pixiv/three-vrm** - Support des modèles VRM (optionnel)
- **Web Speech API** - Synthèse vocale (TTS)
- **Monaco Editor** - Éditeur de code (alternative: custom)

### Comment ça marche ensemble?

1. **Vite** = Outil de build qui:
   - Lance un serveur de développement rapide
   - Bundle React + Three.js ensemble
   - Recharge à chaud pendant le développement

2. **Three.js** = Bibliothèque 3D qui:
   - Crée et anime l'avatar 3D
   - Gère la scène 3D, caméra, lumières
   - Rend tout dans un canvas WebGL

3. **React** = Framework qui:
   - Organise les composants UI
   - Gère l'état de l'application
   - Intègre Three.js dans des composants React

## Démonstration obligatoire

L'avatar doit:
1. Afficher le code Python soumis dans l'éditeur
2. Désigner visuellement la ligne contenant l'erreur
3. Expliquer oralement la correction avec lip-sync
4. Montrer les résultats des tests pytest exécutés
5. Réagir avec des gestes appropriés selon le contexte
