# 🔊 Test et Dépannage du Système Vocal

## Test Rapide dans la Console

Ouvrez la console du navigateur (F12) et collez ces commandes :

### Test 1 : Vérifier support Web Speech API
```javascript
console.log('Support Web Speech API:', 'speechSynthesis' in window);
```

### Test 2 : Lister les voix disponibles
```javascript
const voices = window.speechSynthesis.getVoices();
console.log('Nombre de voix:', voices.length);
console.log('Voix disponibles:', voices.map(v => `${v.name} (${v.lang})`));
```

### Test 3 : Tester une voix simple
```javascript
const utterance = new SpeechSynthesisUtterance('Test');
utterance.lang = 'fr-FR';
window.speechSynthesis.speak(utterance);
```

### Test 4 : Tester avec voix française
```javascript
const voices = window.speechSynthesis.getVoices();
const frVoice = voices.find(v => v.lang.startsWith('fr'));
const utterance = new SpeechSynthesisUtterance('Bonjour, ceci est un test');
utterance.lang = 'fr-FR';
if (frVoice) utterance.voice = frVoice;
window.speechSynthesis.speak(utterance);
```

---

## Problèmes Courants

### Problème 1: Aucune voix disponible
**Symptôme:** `voices.length = 0`

**Solutions:**
1. Attendre 1-2 secondes et réessayer
2. Les voix se chargent de manière asynchrone

```javascript
// Attendre que les voix soient chargées
window.speechSynthesis.onvoiceschanged = () => {
  const voices = window.speechSynthesis.getVoices();
  console.log('Voix chargées:', voices.length);
};
```

### Problème 2: Pas de voix française
**Symptôme:** Aucune voix avec `lang: 'fr-FR'`

**Solutions:**
- Windows: Installer des voix françaises
- Paramètres → Heure et langue → Voix
- Télécharger "Microsoft Hortense" ou "Microsoft Julie"

### Problème 3: Le son ne sort pas
**Causes possibles:**
- Volume Windows à 0
- Onglet navigateur muté (vérifier l'icône de l'onglet)
- Navigateur nécessite une interaction utilisateur d'abord

---

## Debug Notre Application

Ajoutez des console.log pour voir ce qui se passe:

Dans App.jsx, la fonction speakExplanation devrait afficher:
- "Speech started"
- "Available voices: X"
- "Using voice: [nom]"
- "Speaking: [texte]"
- "Speech ended"

Si vous ne voyez PAS ces messages, le problème est dans le code.
Si vous les voyez MAIS n'entendez rien, c'est un problème de configuration système.
