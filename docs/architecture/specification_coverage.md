# Couverture du cahier des charges GMAO

Reference: `Cahier_des_charges_GMAO.pdf`, version 1.0, juillet 2026.

## Socle fonctionnel livre

- Authentification JWT et RBAC reel pour Administrateur, Responsable Maintenance et Technicien.
- Fiches equipements completes: identification, QR Code, code-barres, caracteristiques, fournisseur, organisation, dates, statut et notes.
- Galerie multi-photo: import, camera mobile, photo principale, suppression et zoom.
- Documents techniques et administratifs par machine.
- Checklists personnalisees importees et materialisees dans les ordres de travail.
- Maintenance preventive, corrective, predictive et urgente avec priorite, statut, technicien et durees.
- Calendrier hebdomadaire navigable avec glisser-deposer.
- Historique des interventions dans la fiche machine.
- Pieces compatibles par machine, stock min/max, emplacement, fournisseur et achats automatiques sur seuil.
- Fiches fournisseurs avec historique, dernier achat et montant total.
- Tableau de bord, notifications automatiques in-app et e-mail SMTP/dev-outbox, recherche globale et journal d'audit.
- Exports Excel des equipements, maintenance, performance techniciens, consommation pieces, temps d'arret, couts et analyse des pannes; export PDF du parc et des interventions; export CSV personnalisable.
- Interface responsive, capture photo mobile, QR deep link, API Swagger et Docker.
- Securite operationnelle: JWT avec identifiant de session, revocation de session, statut 2FA configurable, generation de cles API IoT.
- Sauvegarde admin SQLite a la demande et compatibilite PostgreSQL via `DATABASE_URL`.

## Donnees importees

- 59 equipements.
- 41 plans de checklist, soit 426 actions.
- 45 plannings annuels, soit 326 affectations hebdomadaires.
- 41 ordres de travail preventifs generes depuis les plans arrivant a echeance.

## Extensions V2 du chapitre 6

Les fonctions explicitement classees optionnelles/bonus restent des extensions quand elles demandent un fournisseur externe ou des materiels natifs: IA generative, analyse d'image reelle, NFC, GPS, mode hors-ligne natif avec synchronisation, SMS/WhatsApp, portail fournisseur, analytique predictive avancee et multi-site avance.

## Configuration de production restante

- Fournir les parametres SMTP pour envoyer reellement les notifications e-mail; sans SMTP, les e-mails sont journalises dans `backend/mail.outbox.log`.
- Configurer PostgreSQL via `DATABASE_URL`; pour PostgreSQL, la sauvegarde planifiee doit utiliser la politique d'infrastructure cible ou `pg_dump`.
- Fournir le domaine HTTPS final pour imprimer les QR Codes definitifs.
- Activer `GMAO_2FA_ENABLED` et remplacer le code de demonstration par le fournisseur 2FA de l'entreprise avant production.

## Endpoints ajoutes pour la couverture

- `GET /api/admin/security/status`
- `POST /api/admin/security/sessions/revoke`
- `POST /api/admin/email/test`
- `POST /api/admin/backups/sqlite`
- `GET /api/reports/technicians.xlsx`
- `GET /api/reports/parts-consumption.xlsx`
- `GET /api/reports/downtime.xlsx`
- `GET /api/reports/maintenance-cost.xlsx`
- `GET /api/reports/failures.xlsx`
- `GET /api/reports/custom.csv?report=maintenance|parts|equipments`
