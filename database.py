"""
=============================================================================
SAHEL PAY & AGRIFINANCE - Module Base de Données (database.py)
=============================================================================
Gère toutes les opérations SQLite : création des tables, insertion,
lecture et mise à jour des données. Conçu pour migration future PostgreSQL.
=============================================================================
"""

import sqlite3
import os
from datetime import datetime, date

# Chemin vers la base de données SQLite (fichier local)
DB_PATH = "sahel_pay.db"


def get_connection():
    """
    Ouvre et retourne une connexion à la base de données SQLite.
    Le paramètre check_same_thread=False est nécessaire pour Streamlit
    qui utilise plusieurs threads simultanément.
    """
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Permet d'accéder aux colonnes par nom
    conn.execute("PRAGMA foreign_keys = ON")  # Active les clés étrangères
    return conn


def init_database():
    """
    Initialise toutes les tables de la base de données.
    Appelée au démarrage de l'application. Les tables ne sont créées
    que si elles n'existent pas déjà (idempotent).
    """
    conn = get_connection()
    cursor = conn.cursor()

    # --- TABLE MEMBRES (KYC simplifié) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS membres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            prenom TEXT NOT NULL,
            telephone TEXT UNIQUE NOT NULL,
            village TEXT NOT NULL,
            type_membre TEXT NOT NULL CHECK(type_membre IN ('Agriculteur','Éleveur','Commerçant','Femme')),
            solde_total REAL DEFAULT 0.0,
            epargne_totale REAL DEFAULT 0.0,
            date_inscription TEXT DEFAULT CURRENT_TIMESTAMP,
            actif INTEGER DEFAULT 1
        )
    """)

    # --- TABLE ÉPARGNE RÉCOLTE (Produit A) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS epargne_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            membre_id INTEGER NOT NULL,
            type_transaction TEXT NOT NULL CHECK(type_transaction IN ('depot','retrait')),
            montant REAL NOT NULL,
            reference_mm TEXT,
            statut TEXT DEFAULT 'valide' CHECK(statut IN ('valide','en_attente','refuse')),
            date_transaction TEXT DEFAULT CURRENT_TIMESTAMP,
            commentaire TEXT,
            FOREIGN KEY (membre_id) REFERENCES membres(id)
        )
    """)

    # --- TABLE GROUPES DE TONTINE (Produit B) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS groupes_tontine (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom_groupe TEXT NOT NULL,
            description TEXT,
            admin_membre_id INTEGER,
            commission_pct REAL DEFAULT 3.0,  -- Commission entre 2% et 5%
            montant_cotisation REAL NOT NULL,
            frequence TEXT DEFAULT 'hebdomadaire' CHECK(frequence IN ('hebdomadaire','mensuel')),
            date_creation TEXT DEFAULT CURRENT_TIMESTAMP,
            actif INTEGER DEFAULT 1,
            caisse_virtuelle REAL DEFAULT 0.0,
            commissions_collectees REAL DEFAULT 0.0,
            FOREIGN KEY (admin_membre_id) REFERENCES membres(id)
        )
    """)

    # --- TABLE MEMBRES DES GROUPES ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS groupe_membres (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            groupe_id INTEGER NOT NULL,
            membre_id INTEGER NOT NULL,
            date_adhesion TEXT DEFAULT CURRENT_TIMESTAMP,
            ordre_beneficiaire INTEGER,  -- Ordre pour recevoir la tontine
            FOREIGN KEY (groupe_id) REFERENCES groupes_tontine(id),
            FOREIGN KEY (membre_id) REFERENCES membres(id),
            UNIQUE(groupe_id, membre_id)
        )
    """)

    # --- TABLE COTISATIONS TONTINE ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cotisations_tontine (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            groupe_id INTEGER NOT NULL,
            membre_id INTEGER NOT NULL,
            montant REAL NOT NULL,
            commission_prelevee REAL DEFAULT 0.0,
            reference_mm TEXT,
            cycle_numero INTEGER DEFAULT 1,
            date_cotisation TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (groupe_id) REFERENCES groupes_tontine(id),
            FOREIGN KEY (membre_id) REFERENCES membres(id)
        )
    """)

    # --- TABLE CRÉDITS (Produits C & D : Agricole + Élevage) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS credits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            membre_id INTEGER NOT NULL,
            type_credit TEXT NOT NULL CHECK(type_credit IN ('agricole','elevage')),
            sous_type TEXT,  -- Pour élevage: Bovin/Ovin/Caprin/Volaille
            montant_demande REAL NOT NULL,
            montant_accorde REAL,
            taux_interet REAL DEFAULT 5.0,  -- Taux annuel en %
            duree_mois INTEGER NOT NULL,
            date_demande TEXT DEFAULT CURRENT_TIMESTAMP,
            date_decaissement TEXT,
            date_premier_remboursement TEXT,  -- Différé de 3 mois pour agricole
            statut TEXT DEFAULT 'en_attente' CHECK(statut IN ('en_attente','accorde','refuse','solde','en_retard')),
            solde_restant REAL DEFAULT 0.0,
            commentaire_admin TEXT,
            FOREIGN KEY (membre_id) REFERENCES membres(id)
        )
    """)

    # --- TABLE REMBOURSEMENTS CRÉDITS ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS remboursements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            credit_id INTEGER NOT NULL,
            membre_id INTEGER NOT NULL,
            montant_prevu REAL NOT NULL,
            montant_paye REAL DEFAULT 0.0,
            date_echeance TEXT NOT NULL,
            date_paiement TEXT,
            reference_mm TEXT,
            statut TEXT DEFAULT 'en_attente' CHECK(statut IN ('en_attente','paye','retard','partiel')),
            FOREIGN KEY (credit_id) REFERENCES credits(id),
            FOREIGN KEY (membre_id) REFERENCES membres(id)
        )
    """)

    # --- TABLE TRANSACTIONS MARCHÉ (Produit E) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions_marche (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expediteur_id INTEGER NOT NULL,
            destinataire_id INTEGER,  -- NULL si paiement fournisseur
            nom_fournisseur TEXT,     -- Pour paiement fournisseur externe
            type_transaction TEXT NOT NULL CHECK(type_transaction IN ('virement','paiement_fournisseur')),
            montant REAL NOT NULL,
            motif TEXT,
            reference_mm TEXT,
            date_transaction TEXT DEFAULT CURRENT_TIMESTAMP,
            statut TEXT DEFAULT 'complete',
            FOREIGN KEY (expediteur_id) REFERENCES membres(id),
            FOREIGN KEY (destinataire_id) REFERENCES membres(id)
        )
    """)

    # --- TABLE PARAMÈTRES SYSTÈME (Admin) ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS parametres (
            cle TEXT PRIMARY KEY,
            valeur TEXT NOT NULL,
            description TEXT,
            date_modification TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Insertion des paramètres par défaut
    parametres_defaut = [
        ('saison_retrait_active', 'false', 'Autorise les retraits d\'épargne saisonniers'),
        ('date_debut_saison', '2025-10-01', 'Début de la campagne agricole'),
        ('date_fin_saison', '2025-10-31', 'Fin de la période de retrait saisonnier'),
        ('taux_interet_agricole', '5.0', 'Taux d\'intérêt crédit agricole (%)'),
        ('taux_interet_elevage', '6.0', 'Taux d\'intérêt crédit élevage (%)'),
        ('commission_tontine_min', '2.0', 'Commission minimum tontine (%)'),
        ('commission_tontine_max', '5.0', 'Commission maximum tontine (%)'),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO parametres (cle, valeur, description) VALUES (?, ?, ?)",
        parametres_defaut
    )

    conn.commit()
    conn.close()


# =============================================================================
# FONCTIONS MEMBRES
# =============================================================================

def creer_membre(nom, prenom, telephone, village, type_membre):
    """Crée un nouveau membre dans la base de données."""
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO membres (nom, prenom, telephone, village, type_membre)
               VALUES (?, ?, ?, ?, ?)""",
            (nom, prenom, telephone, village, type_membre)
        )
        conn.commit()
        return True, "Membre créé avec succès ✅"
    except sqlite3.IntegrityError:
        return False, "❌ Ce numéro de téléphone est déjà enregistré."
    finally:
        conn.close()


def get_tous_membres():
    """Retourne la liste de tous les membres actifs."""
    conn = get_connection()
    membres = conn.execute(
        "SELECT * FROM membres WHERE actif = 1 ORDER BY nom, prenom"
    ).fetchall()
    conn.close()
    return [dict(m) for m in membres]


def get_membre_by_id(membre_id):
    """Retourne un membre par son ID."""
    conn = get_connection()
    membre = conn.execute(
        "SELECT * FROM membres WHERE id = ?", (membre_id,)
    ).fetchone()
    conn.close()
    return dict(membre) if membre else None


def get_membre_by_telephone(telephone):
    """Retourne un membre par son numéro de téléphone."""
    conn = get_connection()
    membre = conn.execute(
        "SELECT * FROM membres WHERE telephone = ?", (telephone,)
    ).fetchone()
    conn.close()
    return dict(membre) if membre else None


def mettre_a_jour_solde(membre_id, nouveau_solde, nouvelle_epargne=None):
    """Met à jour le solde et/ou l'épargne d'un membre."""
    conn = get_connection()
    if nouvelle_epargne is not None:
        conn.execute(
            "UPDATE membres SET solde_total = ?, epargne_totale = ? WHERE id = ?",
            (nouveau_solde, nouvelle_epargne, membre_id)
        )
    else:
        conn.execute(
            "UPDATE membres SET solde_total = ? WHERE id = ?",
            (nouveau_solde, membre_id)
        )
    conn.commit()
    conn.close()


# =============================================================================
# FONCTIONS ÉPARGNE RÉCOLTE (Produit A)
# =============================================================================

def faire_depot_epargne(membre_id, montant, reference_mm="", commentaire=""):
    """
    Enregistre un dépôt d'épargne pour un membre.
    Met à jour automatiquement le solde et l'épargne du membre.
    """
    conn = get_connection()
    try:
        # Récupérer le membre
        membre = conn.execute(
            "SELECT * FROM membres WHERE id = ?", (membre_id,)
        ).fetchone()
        if not membre:
            return False, "Membre introuvable"

        # Enregistrer la transaction
        conn.execute(
            """INSERT INTO epargne_transactions
               (membre_id, type_transaction, montant, reference_mm, commentaire)
               VALUES (?, 'depot', ?, ?, ?)""",
            (membre_id, montant, reference_mm, commentaire)
        )

        # Mettre à jour l'épargne et le solde du membre
        nouveau_solde = membre['solde_total'] + montant
        nouvelle_epargne = membre['epargne_totale'] + montant
        conn.execute(
            "UPDATE membres SET solde_total = ?, epargne_totale = ? WHERE id = ?",
            (nouveau_solde, nouvelle_epargne, membre_id)
        )
        conn.commit()
        return True, f"Dépôt de {montant:,.0f} FCFA enregistré ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def faire_retrait_epargne(membre_id, montant, reference_mm="", admin_override=False):
    """
    Traite une demande de retrait d'épargne saisonnière.
    Bloque le retrait si hors saison sauf si l'admin le valide.
    """
    conn = get_connection()
    try:
        # Vérifier si la saison de retrait est active
        param = conn.execute(
            "SELECT valeur FROM parametres WHERE cle = 'saison_retrait_active'"
        ).fetchone()
        saison_active = param['valeur'] == 'true' if param else False

        if not saison_active and not admin_override:
            return False, "⚠️ Retraits bloqués hors saison agricole. Contactez l'administrateur."

        # Vérifier le solde d'épargne
        membre = conn.execute(
            "SELECT * FROM membres WHERE id = ?", (membre_id,)
        ).fetchone()
        if membre['epargne_totale'] < montant:
            return False, f"❌ Solde d'épargne insuffisant ({membre['epargne_totale']:,.0f} FCFA disponible)"

        # Enregistrer le retrait
        conn.execute(
            """INSERT INTO epargne_transactions
               (membre_id, type_transaction, montant, reference_mm)
               VALUES (?, 'retrait', ?, ?)""",
            (membre_id, montant, reference_mm)
        )

        # Mettre à jour les soldes
        conn.execute(
            """UPDATE membres
               SET solde_total = solde_total - ?,
                   epargne_totale = epargne_totale - ?
               WHERE id = ?""",
            (montant, montant, membre_id)
        )
        conn.commit()
        return True, f"Retrait de {montant:,.0f} FCFA effectué ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def get_historique_epargne(membre_id):
    """Retourne l'historique des transactions d'épargne d'un membre."""
    conn = get_connection()
    transactions = conn.execute(
        """SELECT * FROM epargne_transactions
           WHERE membre_id = ?
           ORDER BY date_transaction DESC""",
        (membre_id,)
    ).fetchall()
    conn.close()
    return [dict(t) for t in transactions]


# =============================================================================
# FONCTIONS TONTINE (Produit B)
# =============================================================================

def creer_groupe_tontine(nom_groupe, description, admin_id, commission_pct, montant_cotisation, frequence):
    """Crée un nouveau groupe de tontine."""
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO groupes_tontine
               (nom_groupe, description, admin_membre_id, commission_pct, montant_cotisation, frequence)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (nom_groupe, description, admin_id, commission_pct, montant_cotisation, frequence)
        )
        conn.commit()
        return True, "Groupe créé avec succès ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def ajouter_membre_groupe(groupe_id, membre_id, ordre=None):
    """Ajoute un membre à un groupe de tontine."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO groupe_membres (groupe_id, membre_id, ordre_beneficiaire) VALUES (?, ?, ?)",
            (groupe_id, membre_id, ordre)
        )
        conn.commit()
        return True, "Membre ajouté au groupe ✅"
    except sqlite3.IntegrityError:
        return False, "Ce membre est déjà dans le groupe"
    finally:
        conn.close()


def enregistrer_cotisation(groupe_id, membre_id, montant, reference_mm="", cycle=1):
    """
    Enregistre une cotisation de tontine.
    Prélève automatiquement la commission de la plateforme.
    """
    conn = get_connection()
    try:
        # Récupérer le groupe pour calculer la commission
        groupe = conn.execute(
            "SELECT * FROM groupes_tontine WHERE id = ?", (groupe_id,)
        ).fetchone()

        commission = montant * (groupe['commission_pct'] / 100)
        montant_net = montant - commission

        # Enregistrer la cotisation
        conn.execute(
            """INSERT INTO cotisations_tontine
               (groupe_id, membre_id, montant, commission_prelevee, reference_mm, cycle_numero)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (groupe_id, membre_id, montant, commission, reference_mm, cycle)
        )

        # Mettre à jour la caisse du groupe et les commissions collectées
        conn.execute(
            """UPDATE groupes_tontine
               SET caisse_virtuelle = caisse_virtuelle + ?,
                   commissions_collectees = commissions_collectees + ?
               WHERE id = ?""",
            (montant_net, commission, groupe_id)
        )
        conn.commit()
        return True, f"Cotisation enregistrée. Commission prélevée: {commission:,.0f} FCFA ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def get_groupes_tontine():
    """Retourne tous les groupes de tontine actifs."""
    conn = get_connection()
    groupes = conn.execute(
        """SELECT g.*, m.nom || ' ' || m.prenom as nom_admin
           FROM groupes_tontine g
           LEFT JOIN membres m ON g.admin_membre_id = m.id
           WHERE g.actif = 1"""
    ).fetchall()
    conn.close()
    return [dict(g) for g in groupes]


def get_membres_groupe(groupe_id):
    """Retourne les membres d'un groupe de tontine."""
    conn = get_connection()
    membres = conn.execute(
        """SELECT m.*, gm.ordre_beneficiaire, gm.date_adhesion
           FROM membres m
           JOIN groupe_membres gm ON m.id = gm.membre_id
           WHERE gm.groupe_id = ?""",
        (groupe_id,)
    ).fetchall()
    conn.close()
    return [dict(m) for m in membres]


def get_cotisations_groupe(groupe_id):
    """Retourne l'historique des cotisations d'un groupe."""
    conn = get_connection()
    cotisations = conn.execute(
        """SELECT c.*, m.nom || ' ' || m.prenom as nom_membre
           FROM cotisations_tontine c
           JOIN membres m ON c.membre_id = m.id
           WHERE c.groupe_id = ?
           ORDER BY c.date_cotisation DESC""",
        (groupe_id,)
    ).fetchall()
    conn.close()
    return [dict(c) for c in cotisations]


# =============================================================================
# FONCTIONS CRÉDITS (Produits C & D)
# =============================================================================

def demander_credit(membre_id, type_credit, montant, duree_mois, sous_type=None):
    """
    Soumet une demande de crédit.
    Vérifie la règle : montant max = 2x l'épargne du membre.
    """
    conn = get_connection()
    try:
        membre = conn.execute(
            "SELECT * FROM membres WHERE id = ?", (membre_id,)
        ).fetchone()

        # Règle métier : plafond = 2x l'épargne
        plafond = membre['epargne_totale'] * 2
        if montant > plafond:
            return False, f"❌ Montant trop élevé. Votre plafond est {plafond:,.0f} FCFA (2x votre épargne de {membre['epargne_totale']:,.0f} FCFA)"

        conn.execute(
            """INSERT INTO credits
               (membre_id, type_credit, sous_type, montant_demande, duree_mois, statut)
               VALUES (?, ?, ?, ?, ?, 'en_attente')""",
            (membre_id, type_credit, sous_type, montant, duree_mois)
        )
        conn.commit()
        return True, "Demande de crédit soumise ✅ En attente de validation admin."
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def valider_credit(credit_id, montant_accorde, commentaire=""):
    """
    L'admin valide et décaisse un crédit.
    Génère automatiquement l'échéancier de remboursement différé.
    """
    conn = get_connection()
    try:
        credit = conn.execute(
            "SELECT * FROM credits WHERE id = ?", (credit_id,)
        ).fetchone()

        date_decaissement = datetime.now()

        # Calcul du différé selon le type de crédit
        # Agricole: premier remboursement après 3 mois
        # Élevage: premier remboursement à la fin du cycle
        if credit['type_credit'] == 'agricole':
            mois_differe = 3
        else:
            mois_differe = credit['duree_mois']  # Fin de cycle pour l'élevage

        # Récupérer le taux d'intérêt selon le type
        taux_key = f"taux_interet_{credit['type_credit']}"
        param = conn.execute(
            "SELECT valeur FROM parametres WHERE cle = ?", (taux_key,)
        ).fetchone()
        taux = float(param['valeur']) if param else 5.0

        # Calculer les mensualités avec intérêts simples
        interet_total = montant_accorde * (taux / 100) * (credit['duree_mois'] / 12)
        montant_total = montant_accorde + interet_total
        nb_echeances = credit['duree_mois'] - mois_differe if credit['type_credit'] == 'agricole' else 1
        nb_echeances = max(1, nb_echeances)
        mensualite = montant_total / nb_echeances

        # Mettre à jour le crédit
        conn.execute(
            """UPDATE credits
               SET statut = 'accorde', montant_accorde = ?,
                   date_decaissement = ?, solde_restant = ?,
                   commentaire_admin = ?
               WHERE id = ?""",
            (montant_accorde, date_decaissement.isoformat(), montant_total, commentaire, credit_id)
        )

        # Mettre à jour le solde du membre
        membre = conn.execute(
            "SELECT * FROM membres WHERE id = ?", (credit['membre_id'],)
        ).fetchone()
        conn.execute(
            "UPDATE membres SET solde_total = solde_total + ? WHERE id = ?",
            (montant_accorde, credit['membre_id'])
        )

        # Générer l'échéancier de remboursement
        from datetime import timedelta
        import calendar

        def add_months(dt, months):
            month = dt.month - 1 + months
            year = dt.year + month // 12
            month = month % 12 + 1
            day = min(dt.day, calendar.monthrange(year, month)[1])
            return dt.replace(year=year, month=month, day=day)

        for i in range(nb_echeances):
            date_echeance = add_months(date_decaissement, mois_differe + i + 1)
            conn.execute(
                """INSERT INTO remboursements
                   (credit_id, membre_id, montant_prevu, date_echeance, statut)
                   VALUES (?, ?, ?, ?, 'en_attente')""",
                (credit_id, credit['membre_id'], mensualite, date_echeance.strftime('%Y-%m-%d'))
            )

        conn.commit()
        return True, f"Crédit de {montant_accorde:,.0f} FCFA validé et décaissé ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def payer_echeance(remboursement_id, montant_paye, reference_mm=""):
    """Enregistre le paiement d'une échéance de remboursement."""
    conn = get_connection()
    try:
        remb = conn.execute(
            "SELECT * FROM remboursements WHERE id = ?", (remboursement_id,)
        ).fetchone()

        statut = 'paye' if montant_paye >= remb['montant_prevu'] else 'partiel'

        conn.execute(
            """UPDATE remboursements
               SET montant_paye = ?, date_paiement = ?, reference_mm = ?, statut = ?
               WHERE id = ?""",
            (montant_paye, datetime.now().isoformat(), reference_mm, statut, remboursement_id)
        )

        # Réduire le solde restant du crédit
        conn.execute(
            "UPDATE credits SET solde_restant = solde_restant - ? WHERE id = ?",
            (montant_paye, remb['credit_id'])
        )

        # Déduire du solde du membre
        conn.execute(
            "UPDATE membres SET solde_total = solde_total - ? WHERE id = ?",
            (montant_paye, remb['membre_id'])
        )

        conn.commit()
        return True, f"Paiement de {montant_paye:,.0f} FCFA enregistré ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def get_credits_membre(membre_id):
    """Retourne tous les crédits d'un membre."""
    conn = get_connection()
    credits = conn.execute(
        "SELECT * FROM credits WHERE membre_id = ? ORDER BY date_demande DESC",
        (membre_id,)
    ).fetchall()
    conn.close()
    return [dict(c) for c in credits]


def get_echeancier_credit(credit_id):
    """Retourne l'échéancier de remboursement d'un crédit."""
    conn = get_connection()
    echeancier = conn.execute(
        """SELECT * FROM remboursements WHERE credit_id = ?
           ORDER BY date_echeance""",
        (credit_id,)
    ).fetchall()
    conn.close()
    return [dict(e) for e in echeancier]


def get_credits_en_attente():
    """Retourne tous les crédits en attente de validation."""
    conn = get_connection()
    credits = conn.execute(
        """SELECT c.*, m.nom || ' ' || m.prenom as nom_membre,
                  m.telephone, m.epargne_totale
           FROM credits c
           JOIN membres m ON c.membre_id = m.id
           WHERE c.statut = 'en_attente'
           ORDER BY c.date_demande""",
    ).fetchall()
    conn.close()
    return [dict(c) for c in credits]


def get_tous_credits_actifs():
    """Retourne tous les crédits actifs (accordés, non soldés)."""
    conn = get_connection()
    credits = conn.execute(
        """SELECT c.*, m.nom || ' ' || m.prenom as nom_membre
           FROM credits c
           JOIN membres m ON c.membre_id = m.id
           WHERE c.statut IN ('accorde', 'en_retard')"""
    ).fetchall()
    conn.close()
    return [dict(c) for c in credits]


# =============================================================================
# FONCTIONS PAIEMENT MARCHÉ (Produit E)
# =============================================================================

def effectuer_virement(expediteur_id, destinataire_id, montant, motif="", reference_mm=""):
    """
    Effectue un virement entre deux membres.
    Vérifie le solde de l'expéditeur et met à jour les deux comptes.
    """
    conn = get_connection()
    try:
        expediteur = conn.execute(
            "SELECT * FROM membres WHERE id = ?", (expediteur_id,)
        ).fetchone()

        if expediteur['solde_total'] < montant:
            return False, f"❌ Solde insuffisant ({expediteur['solde_total']:,.0f} FCFA disponible)"

        # Débiter l'expéditeur
        conn.execute(
            "UPDATE membres SET solde_total = solde_total - ? WHERE id = ?",
            (montant, expediteur_id)
        )
        # Créditer le destinataire
        conn.execute(
            "UPDATE membres SET solde_total = solde_total + ? WHERE id = ?",
            (montant, destinataire_id)
        )
        # Enregistrer la transaction
        conn.execute(
            """INSERT INTO transactions_marche
               (expediteur_id, destinataire_id, type_transaction, montant, motif, reference_mm)
               VALUES (?, ?, 'virement', ?, ?, ?)""",
            (expediteur_id, destinataire_id, montant, motif, reference_mm)
        )
        conn.commit()
        return True, f"Virement de {montant:,.0f} FCFA effectué ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def payer_fournisseur(expediteur_id, nom_fournisseur, montant, motif="", reference_mm=""):
    """Enregistre un paiement à un fournisseur externe."""
    conn = get_connection()
    try:
        membre = conn.execute(
            "SELECT * FROM membres WHERE id = ?", (expediteur_id,)
        ).fetchone()

        if membre['solde_total'] < montant:
            return False, f"❌ Solde insuffisant ({membre['solde_total']:,.0f} FCFA disponible)"

        conn.execute(
            "UPDATE membres SET solde_total = solde_total - ? WHERE id = ?",
            (montant, expediteur_id)
        )
        conn.execute(
            """INSERT INTO transactions_marche
               (expediteur_id, nom_fournisseur, type_transaction, montant, motif, reference_mm)
               VALUES (?, ?, 'paiement_fournisseur', ?, ?, ?)""",
            (expediteur_id, nom_fournisseur, montant, motif, reference_mm)
        )
        conn.commit()
        return True, f"Paiement de {montant:,.0f} FCFA à {nom_fournisseur} enregistré ✅"
    except Exception as e:
        return False, f"Erreur: {str(e)}"
    finally:
        conn.close()


def get_historique_marche(membre_id):
    """Retourne l'historique des transactions marché d'un membre."""
    conn = get_connection()
    transactions = conn.execute(
        """SELECT t.*,
                  m1.nom || ' ' || m1.prenom as nom_expediteur,
                  m2.nom || ' ' || m2.prenom as nom_destinataire
           FROM transactions_marche t
           JOIN membres m1 ON t.expediteur_id = m1.id
           LEFT JOIN membres m2 ON t.destinataire_id = m2.id
           WHERE t.expediteur_id = ? OR t.destinataire_id = ?
           ORDER BY t.date_transaction DESC""",
        (membre_id, membre_id)
    ).fetchall()
    conn.close()
    return [dict(t) for t in transactions]


# =============================================================================
# FONCTIONS DASHBOARD ADMIN
# =============================================================================

def get_stats_globales():
    """Retourne les statistiques globales pour le tableau de bord admin."""
    conn = get_connection()

    stats = {}

    # Total épargne collectée
    r = conn.execute("SELECT SUM(epargne_totale) as total FROM membres").fetchone()
    stats['total_epargne'] = r['total'] or 0

    # Total prêts actifs
    r = conn.execute(
        "SELECT SUM(solde_restant) as total FROM credits WHERE statut IN ('accorde','en_retard')"
    ).fetchone()
    stats['total_prets_actifs'] = r['total'] or 0

    # Nombre de membres
    r = conn.execute("SELECT COUNT(*) as nb FROM membres WHERE actif = 1").fetchone()
    stats['nb_membres'] = r['nb'] or 0

    # Nombre de crédits actifs
    r = conn.execute(
        "SELECT COUNT(*) as nb FROM credits WHERE statut IN ('accorde','en_retard')"
    ).fetchone()
    stats['nb_credits_actifs'] = r['nb'] or 0

    # Taux de remboursement
    total_prevu = conn.execute(
        "SELECT SUM(montant_prevu) as total FROM remboursements WHERE date_echeance <= date('now')"
    ).fetchone()['total'] or 1
    total_paye = conn.execute(
        "SELECT SUM(montant_paye) as total FROM remboursements WHERE statut IN ('paye','partiel')"
    ).fetchone()['total'] or 0
    stats['taux_remboursement'] = min(100, (total_paye / total_prevu) * 100) if total_prevu > 0 else 0

    # Commissions tontines
    r = conn.execute("SELECT SUM(commissions_collectees) as total FROM groupes_tontine").fetchone()
    stats['commissions_tontine'] = r['total'] or 0

    # Évolution mensuelle des dépôts (12 derniers mois)
    depots_mensuels = conn.execute(
        """SELECT strftime('%Y-%m', date_transaction) as mois,
                  SUM(montant) as total
           FROM epargne_transactions
           WHERE type_transaction = 'depot'
           GROUP BY mois
           ORDER BY mois DESC
           LIMIT 12"""
    ).fetchall()
    stats['depots_mensuels'] = [dict(d) for d in depots_mensuels]

    # Répartition par type de membre
    repartition = conn.execute(
        "SELECT type_membre, COUNT(*) as nb FROM membres GROUP BY type_membre"
    ).fetchall()
    stats['repartition_membres'] = [dict(r) for r in repartition]

    conn.close()
    return stats


def get_parametre(cle):
    """Récupère la valeur d'un paramètre système."""
    conn = get_connection()
    param = conn.execute(
        "SELECT valeur FROM parametres WHERE cle = ?", (cle,)
    ).fetchone()
    conn.close()
    return param['valeur'] if param else None


def set_parametre(cle, valeur):
    """Modifie la valeur d'un paramètre système."""
    conn = get_connection()
    conn.execute(
        "UPDATE parametres SET valeur = ?, date_modification = CURRENT_TIMESTAMP WHERE cle = ?",
        (valeur, cle)
    )
    conn.commit()
    conn.close()


def get_tous_remboursements_echeance():
    """Retourne toutes les échéances dues ou en retard."""
    conn = get_connection()
    echeances = conn.execute(
        """SELECT r.*, m.nom || ' ' || m.prenom as nom_membre,
                  m.telephone, c.type_credit
           FROM remboursements r
           JOIN membres m ON r.membre_id = m.id
           JOIN credits c ON r.credit_id = c.id
           WHERE r.statut IN ('en_attente', 'retard')
           ORDER BY r.date_echeance"""
    ).fetchall()
    conn.close()
    return [dict(e) for e in echeances]
