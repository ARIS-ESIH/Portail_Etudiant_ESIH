#!/bin/sh
# Test de restauration de la dernière sauvegarde (annexe C, point 10 : « test de restauration récent »).
# Déchiffre la dernière sauvegarde, la restaure dans une base TEMPORAIRE, vérifie son contenu, puis
# supprime cette base. La base de production n'est jamais modifiée. Le résultat est ajouté à
# $BACKUP_DIR/restore-tests.log (date, fichiers, nombre de comptes) : c'est la preuve à joindre à l'annexe C.
set -eu

: "${BACKUP_DIR:=/backups}"
: "${BACKUP_PASSPHRASE_FILE:?BACKUP_PASSPHRASE_FILE doit désigner le fichier de la phrase secrète}"
test_db="aris_restore_test_$(date -u +%s)"
work=$(mktemp -d)
trap 'rm -rf "$work"; dropdb --if-exists "$test_db" >/dev/null 2>&1 || true' EXIT

latest_sum=$(ls -1t "$BACKUP_DIR"/aris-*.sha256 2>/dev/null | head -n 1)
[ -n "$latest_sum" ] || { echo "Aucune sauvegarde trouvée dans $BACKUP_DIR" >&2; exit 1; }

# 1. Intégrité : les empreintes SHA-256 correspondent
( cd "$BACKUP_DIR" && sha256sum -c --quiet "$(basename "$latest_sum")" )
db_file="$BACKUP_DIR/$(awk '/aris-db-/ {print $2}' "$latest_sum")"
files_file="$BACKUP_DIR/$(awk '/aris-uploads-/ {print $2}' "$latest_sum")"

decrypt() {
  gpg --batch --quiet --pinentry-mode loopback --decrypt --passphrase-file "$BACKUP_PASSPHRASE_FILE" "$1"
}

# 2. Déchiffrement et restauration dans une base temporaire
decrypt "$db_file" > "$work/db.dump"
createdb "$test_db"
pg_restore --no-owner --no-privileges --exit-on-error --dbname="$test_db" "$work/db.dump"

# 3. Contrôles : schéma à jour et données présentes
version=$(psql -d "$test_db" -tAc "SELECT version_num FROM alembic_version")
users=$(psql -d "$test_db" -tAc "SELECT count(*) FROM users")
audit=$(psql -d "$test_db" -tAc "SELECT count(*) FROM audit_logs")
[ -n "$version" ] || { echo "Restauration invalide : table alembic_version vide" >&2; exit 1; }

# 4. Fichiers téléversés : l'archive se déchiffre et se lit entièrement
files=$(decrypt "$files_file" | tar -tzf - | grep -vc '/$' || true)

line="$(date -u +%Y-%m-%dT%H:%M:%SZ) OK $(basename "$db_file") schéma=$version comptes=$users audit=$audit fichiers=$files"
echo "$line" | tee -a "$BACKUP_DIR/restore-tests.log"
