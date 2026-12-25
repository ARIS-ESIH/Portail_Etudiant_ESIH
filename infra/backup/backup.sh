#!/bin/sh
# Sauvegarde chiffrée du Portail Étudiant ESIH (annexe C, point 10).
#   - base PostgreSQL : pg_dump au format personnalisé ;
#   - fichiers téléversés : archive tar.gz ;
#   - chaque fichier est chiffré (GnuPG, AES-256, phrase secrète) puis contrôlé par empreinte SHA-256.
# Variables : PGHOST PGPORT PGUSER PGPASSWORD PGDATABASE, BACKUP_DIR, UPLOADS_DIR,
#             BACKUP_PASSPHRASE_FILE (fichier contenant la phrase secrète), RETENTION_DAYS (défaut 30).
set -eu

: "${BACKUP_DIR:=/backups}"
: "${UPLOADS_DIR:=/var/lib/aris-portal/uploads}"
: "${RETENTION_DAYS:=30}"
: "${BACKUP_PASSPHRASE_FILE:?BACKUP_PASSPHRASE_FILE doit désigner le fichier de la phrase secrète}"
[ -s "$BACKUP_PASSPHRASE_FILE" ] || { echo "Phrase secrète vide ou introuvable : $BACKUP_PASSPHRASE_FILE" >&2; exit 1; }

stamp=$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$BACKUP_DIR"
umask 077

encrypt() {
  gpg --batch --yes --quiet --pinentry-mode loopback --symmetric --cipher-algo AES256 \
      --passphrase-file "$BACKUP_PASSPHRASE_FILE" --output "$1"
}

db_file="$BACKUP_DIR/aris-db-$stamp.dump.gpg"
pg_dump --format=custom --no-owner --no-privileges | encrypt "$db_file"

files_file="$BACKUP_DIR/aris-uploads-$stamp.tar.gz.gpg"
if [ -d "$UPLOADS_DIR" ]; then
  tar -C "$UPLOADS_DIR" -czf - . | encrypt "$files_file"
else
  echo "Dossier des téléversements absent ($UPLOADS_DIR) : archive vide." >&2
  tar -czf - -T /dev/null | encrypt "$files_file"
fi

( cd "$BACKUP_DIR" && sha256sum "$(basename "$db_file")" "$(basename "$files_file")" > "aris-$stamp.sha256" )

# Rotation : suppression des sauvegardes plus anciennes que RETENTION_DAYS jours
find "$BACKUP_DIR" -maxdepth 1 -name 'aris-*' -type f -mtime +"$RETENTION_DAYS" -delete

echo "Sauvegarde chiffrée terminée : $db_file, $files_file"
