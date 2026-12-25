# Image des tâches de sauvegarde : outils PostgreSQL 16 + GnuPG
FROM postgres:16-alpine
RUN apk add --no-cache gnupg tar coreutils findutils
COPY infra/backup/backup.sh infra/backup/restore-test.sh /usr/local/bin/
ENTRYPOINT []
CMD ["backup.sh"]
