// 🔍 SCRIPT DE DIAGNOSTIC VOCAL
// Copiez-collez ce code entier dans la console (F12) pour diagnostiquer le problème

console.clear();
console.log('%c🔍 DIAGNOSTIC VOCAL - DÉBUT', 'background: #667eea; color: white; padding: 10px; font-size: 16px; font-weight: bold;');
console.log('\n');

// 1. Vérifier support Web Speech API
console.log('%c1️⃣ Support Web Speech API', 'color: #4ade80; font-weight: bold; font-size: 14px');
const hasSupport = 'speechSynthesis' in window;
if (hasSupport) {
  console.log('✅ Web Speech API disponible');
} else {
  console.error('❌ Web Speech API NON supportée sur ce navigateur!');
}
console.log('\n');

// 2. Lister toutes les voix
console.log('%c2️⃣ Toutes les Voix Disponibles', 'color: #4ade80; font-weight: bold; font-size: 14px');
const voices = window.speechSynthesis.getVoices();
console.log(`Total: ${voices.length} voix`);
console.log('\n');

// 3. Voix LOCALES françaises
console.log('%c3️⃣ Voix LOCALES Françaises (Recommandées)', 'color: #4ade80; font-weight: bold; font-size: 14px');
const localFrench = voices.filter(v => v.lang.startsWith('fr') && v.localService);
if (localFrench.length > 0) {
  console.log(`✅ ${localFrench.length} voix locales françaises trouvées:`);
  localFrench.forEach((v, i) => {
    console.log(`  ${i + 1}. %c${v.name}%c | ${v.lang} | LOCAL`, 'color: #60a5fa; font-weight: bold', 'color: inherit');
  });
} else {
  console.warn('⚠️ AUCUNE voix locale française trouvée!');
  console.log('   → Vous devez installer une voix française sur Windows');
}
console.log('\n');

// 4. Voix ONLINE françaises (non recommandées)
console.log('%c4️⃣ Voix ONLINE Françaises (Non Recommandées)', 'color: #f59e0b; font-weight: bold; font-size: 14px');
const onlineFrench = voices.filter(v => v.lang.startsWith('fr') && !v.localService);
if (onlineFrench.length > 0) {
  console.log(`⚠️ ${onlineFrench.length} voix online françaises (peuvent échouer):`);
  onlineFrench.forEach((v, i) => {
    console.log(`  ${i + 1}. %c${v.name}%c | ${v.lang} | ONLINE`, 'color: #f87171; font-weight: bold', 'color: inherit');
  });
} else {
  console.log('✓ Aucune voix online française');
}
console.log('\n');

// 5. Voix LOCALES (toutes langues)
console.log('%c5️⃣ Toutes les Voix LOCALES (Backup)', 'color: #4ade80; font-weight: bold; font-size: 14px');
const allLocal = voices.filter(v => v.localService);
if (allLocal.length > 0) {
  console.log(`✅ ${allLocal.length} voix locales trouvées (toutes langues):`);
  allLocal.slice(0, 10).forEach((v, i) => {
    const flag = v.lang.startsWith('fr') ? '🇫🇷' : v.lang.startsWith('en') ? '🇬🇧' : '🌍';
    console.log(`  ${flag} ${v.name} | ${v.lang}`);
  });
  if (allLocal.length > 10) {
    console.log(`  ... et ${allLocal.length - 10} autres`);
  }
} else {
  console.error('❌ AUCUNE voix locale trouvée! Problème système Windows.');
}
console.log('\n');

// 6. Test de synthèse vocale
console.log('%c6️⃣ Test de Synthèse Vocale', 'color: #4ade80; font-weight: bold; font-size: 14px');

function testVoice(voice, text) {
  return new Promise((resolve, reject) => {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.voice = voice;
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    
    utterance.onstart = () => {
      console.log(`▶️ Test démarré avec: ${voice.name}`);
    };
    
    utterance.onend = () => {
      console.log(`✅ Test réussi avec: ${voice.name}`);
      resolve(true);
    };
    
    utterance.onerror = (e) => {
      console.error(`❌ Test échoué avec ${voice.name}: ${e.error}`);
      reject(e.error);
    };
    
    window.speechSynthesis.speak(utterance);
  });
}

// Test avec la première voix locale française
if (localFrench.length > 0) {
  console.log(`🧪 Test avec voix locale française: ${localFrench[0].name}`);
  testVoice(localFrench[0], 'Bonjour, test vocal en français.')
    .then(() => console.log('%c✅ SUCCÈS: La voix locale française fonctionne!', 'background: #10b981; color: white; padding: 5px; font-weight: bold'))
    .catch(err => console.error('%c❌ ÉCHEC: La voix locale française ne fonctionne pas: ' + err, 'background: #ef4444; color: white; padding: 5px; font-weight: bold'));
} else if (allLocal.length > 0) {
  console.log(`🧪 Test avec voix locale (non française): ${allLocal[0].name}`);
  testVoice(allLocal[0], 'Hello, voice test.')
    .then(() => console.log('%c✅ SUCCÈS: Une voix locale fonctionne (mais pas française)', 'background: #f59e0b; color: white; padding: 5px; font-weight: bold'))
    .catch(err => console.error('%c❌ ÉCHEC: Aucune voix locale ne fonctionne: ' + err, 'background: #ef4444; color: white; padding: 5px; font-weight: bold'));
} else {
  console.error('%c❌ AUCUNE VOIX LOCALE: Impossible de tester', 'background: #ef4444; color: white; padding: 5px; font-weight: bold');
}

console.log('\n');
console.log('%c🔍 DIAGNOSTIC VOCAL - FIN', 'background: #667eea; color: white; padding: 10px; font-size: 16px; font-weight: bold;');
console.log('\n');

// 7. Résumé et recommandations
console.log('%c📋 RÉSUMÉ ET RECOMMANDATIONS', 'color: #a855f7; font-weight: bold; font-size: 14px');

if (localFrench.length > 0) {
  console.log('%c✅ Situation: BONNE', 'color: #10b981; font-weight: bold');
  console.log(`Vous avez ${localFrench.length} voix locales françaises.`);
  console.log('Le code devrait sélectionner:', localFrench[0].name);
} else if (allLocal.length > 0) {
  console.log('%c⚠️ Situation: MOYENNE', 'color: #f59e0b; font-weight: bold');
  console.log('Vous avez des voix locales mais pas en français.');
  console.log('Recommandation: Installez une voix française sur Windows.');
  console.log('   Paramètres → Heure et langue → Langue → Français → Options → Synthèse vocale');
} else {
  console.log('%c❌ Situation: PROBLÉMATIQUE', 'color: #ef4444; font-weight: bold');
  console.log('Aucune voix locale trouvée.');
  console.log('Actions:');
  console.log('  1. Vérifiez que le service audio Windows est actif');
  console.log('  2. Installez des voix Windows (Paramètres → Synthèse vocale)');
  console.log('  3. Redémarrez le navigateur');
}

console.log('\n');
console.log('Pour plus d\'aide, consultez: FIX_ONLINE_VOICE.md');
