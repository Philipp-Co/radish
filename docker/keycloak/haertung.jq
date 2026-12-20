# Werte, die mehrere Realms auf dem Server gleich haben sollen. Eingebunden mit
# `include "haertung";` von realm-production.jq (Realm radish) und
# master-config.jq (Realm master); jq braucht dafuer -L mit diesem Verzeichnis
# (docker/keycloak/Dockerfile, Stage realm).

# Schutz gegen Passwort-Raten: Nach 5 Fehlversuchen eine Minute gesperrt, bei
# weiteren laenger, hoechstens 15 Minuten; nach 12 Stunden ohne Fehlversuch
# zaehlt Keycloak neu. Nicht dauerhaft, sonst koennte jeder ein fremdes Konto
# mit falschen Passwoertern aussperren.
def bruteforce: {
  bruteForceProtected: true,
  permanentLockout: false,
  failureFactor: 5,
  waitIncrementSeconds: 60,
  maxFailureWaitSeconds: 900,
  maxDeltaTimeSeconds: 43200
};
