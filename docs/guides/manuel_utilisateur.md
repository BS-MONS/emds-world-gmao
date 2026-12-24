# User Manual - EMDS World

Welcome to the **EMDS World** user guide. This manual explains how to use the available features for each user profile.

---

## 1. Démarrage Rapide (Accès & Connexion)

Lors du premier lancement de l'application, l'écran de connexion s'affiche. Pour faciliter vos tests de développement, un menu déroulant vous permet de sélectionner un profil prédéfini. Cliquez sur le profil souhaité puis sur **Se Connecter**.

### Comptes de Test pré-configurés
- **Administrateur** : Identifiant `admin` / Mot de passe `admin`
- **Responsable Maintenance** : Identifiant `manager` / Mot de passe `manager`
- **Technicien** : Identifiant `tech1` (ou `tech2`) / Mot de passe `tech`

> [!TIP]
> **Simulateur de rôle instantané** : Une fois connecté, un panneau de simulation situé en haut à droite de l'écran vous permet de basculer de rôle à la volée (Admin, Manager, Tech) pour observer les restrictions d'accès du système en direct.

---

## 2. Guide d'utilisation par Rôle (Workflows)

### 2.1 Rôle : Administrateur Système
L'administrateur supervise la sécurité globale et le système.
- **Journal d'Audit** : Consultez l'historique complet de toutes les actions (créations de machines, clôtures, modifications) avec horodatage et nom d'utilisateur dans l'onglet **Journal d'Audit**.
- **Gestion des Droits** : Vous pouvez modifier les rôles et droits du personnel technique.

### 2.2 Rôle : Responsable Maintenance (Manager)
Le responsable gère le parc machine, planifie le travail et supervise le budget.
- **Création d'Équipement** : Cliquez sur "Ajouter manuellement" dans l'onglet **Parc Équipements**.
- **Simulateur OCR de Plaque** : Pour éviter la saisie manuelle, cliquez sur **Simuler Scan OCR Plaque** lors de la création. Le système pré-remplira automatiquement les champs (modèle, numéro de série, fabricant) d'après l'image de la plaque !
- **Importation Excel** : Cliquez sur **Importer Fichier Excel** pour charger plusieurs machines en une seule fois dans la base.
- **Planification des interventions** : Allez sur l'onglet **Calendrier Semaine** ou **Interventions**. Remplissez le formulaire (priorité, date, checklist de terrain requise) et assignez un technicien.
- **Drag & Drop** : Reprogrammez des tâches sur le calendrier hebdomadaire en glissant-déposant la fiche sur le jour souhaité.
- **Suivi des Stocks & Achats** : Surveillez les alertes de stock bas. Validez les demandes d'achats automatiques pour réapprovisionner l'entrepôt.

### 2.3 Rôle : Technicien Terrain
Le technicien intervient directement sur les machines.
- **Scan de QR Code** : Sur le terrain, utilisez le champ "Scanner QR Code" dans l'onglet **Parc Équipements** pour ouvrir instantanément la fiche technique d'une machine.
- **Consultation des Bons de Travail** : L'onglet **Interventions** affiche les tâches qui vous sont affectées. Cliquez sur "Inspecter" pour voir le travail demandé.
- **Remplissage de la Checklist** : Cochez les cases des tâches réalisées, saisissez les valeurs mesurées (température, pression) et cochez le résultat de test (Pass/Fail).
- **Clôture & Signature** : Cliquez sur **Clôturer l'Intervention**. Saisissez le temps passé réel, ajoutez un commentaire et signez directement à l'écran à l'aide de votre souris ou écran tactile avant de valider.

---

## 3. Démonstration de la Console IoT & Alertes Automatiques

Pour tester la réactivité intelligente de la GMAO :
1. Allez sur l'onglet **Console IoT Sim**.
2. Observez les capteurs en direct (ils varient légèrement pour simuler une activité réelle).
3. Cliquez sur l'un des boutons d'alarme (par exemple, **Simuler Surchauffe** sur le compresseur EQ-001).
4. Le capteur passera au statut rouge **ALERT**.
5. **Comportement Automatique** : La GMAO crée instantanément une intervention corrective urgente en panne critique, affectée par défaut au technicien d'astreinte, et change le statut de la machine sur le **Plan de l'Usine** en rouge **En panne**.
