"""
=============================================================================
SAHEL PAY & AGRIFINANCE - Module Utilitaires (utils.py)
=============================================================================
Fonctions de formatage, génération PDF, export Excel, et CSS personnalisé.
=============================================================================
"""

import pandas as pd
import io
from datetime import datetime, date
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT


# =============================================================================
# FORMATAGE DES MONTANTS
# =============================================================================

def format_fcfa(montant):
    """Formate un montant en FCFA avec séparateurs de milliers."""
    if montant is None:
        return "0 FCFA"
    return f"{montant:,.0f} FCFA".replace(",", " ")


def format_date(date_str):
    """Formate une date ISO en format lisible en français."""
    if not date_str:
        return "N/A"
    try:
        if "T" in str(date_str):
            dt = datetime.fromisoformat(str(date_str).split(".")[0])
        else:
            dt = datetime.strptime(str(date_str)[:10], "%Y-%m-%d")
        mois = ["Jan","Fév","Mar","Avr","Mai","Jun","Jul","Aoû","Sep","Oct","Nov","Déc"]
        return f"{dt.day:02d} {mois[dt.month-1]} {dt.year}"
    except:
        return str(date_str)[:10]


def statut_badge(statut):
    """Retourne un emoji de statut pour affichage dans les tableaux."""
    badges = {
        'valide': '✅ Validé',
        'en_attente': '⏳ En attente',
        'refuse': '❌ Refusé',
        'accorde': '✅ Accordé',
        'solde': '💚 Soldé',
        'en_retard': '🔴 En retard',
        'paye': '✅ Payé',
        'retard': '⚠️ Retard',
        'partiel': '🔶 Partiel',
        'complete': '✅ Complète',
    }
    return badges.get(statut, statut)


def calculer_jours_retard(date_echeance_str):
    """Calcule le nombre de jours de retard pour une échéance."""
    try:
        date_echeance = datetime.strptime(str(date_echeance_str)[:10], "%Y-%m-%d").date()
        aujourd_hui = date.today()
        if aujourd_hui > date_echeance:
            return (aujourd_hui - date_echeance).days
        return 0
    except:
        return 0


# =============================================================================
# GÉNÉRATION PDF - HISTORIQUE TONTINE
# =============================================================================

def generer_pdf_tontine(nom_groupe, membres, cotisations, stats_groupe):
    """
    Génère un rapport PDF professionnel pour un groupe de tontine.
    Utilise ReportLab avec les couleurs Sahel (Terracotta, Sable).
    Retourne le PDF en bytes pour téléchargement Streamlit.
    """
    buffer = io.BytesIO()

    # Couleurs thème Sahel
    TERRACOTTA = colors.HexColor('#C1440E')
    SABLE = colors.HexColor('#F5DEB3')
    VERT_ACACIA = colors.HexColor('#5C7A3E')
    BLANC = colors.white

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    story = []

    # Style titre principal
    style_titre = ParagraphStyle(
        'TitreSahel',
        parent=styles['Title'],
        fontSize=18,
        textColor=TERRACOTTA,
        spaceAfter=6,
        alignment=TA_CENTER
    )

    style_sous_titre = ParagraphStyle(
        'SousTitre',
        parent=styles['Normal'],
        fontSize=11,
        textColor=VERT_ACACIA,
        spaceAfter=4,
        alignment=TA_CENTER
    )

    style_section = ParagraphStyle(
        'Section',
        parent=styles['Heading2'],
        fontSize=13,
        textColor=TERRACOTTA,
        spaceAfter=6,
        spaceBefore=12
    )

    style_normal = ParagraphStyle(
        'Normal_FR',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=4
    )

    # En-tête du document
    story.append(Paragraph("🌾 SAHEL PAY & AGRIFINANCE", style_titre))
    story.append(Paragraph("Rapport de Tontine Digitale", style_sous_titre))
    story.append(HRFlowable(width="100%", thickness=2, color=TERRACOTTA))
    story.append(Spacer(1, 0.5*cm))

    # Informations du groupe
    story.append(Paragraph(f"Groupe : {nom_groupe}", style_section))
    story.append(Paragraph(
        f"Date de génération : {format_date(datetime.now().isoformat())} | "
        f"Caisse totale : {format_fcfa(stats_groupe.get('caisse_virtuelle', 0))} | "
        f"Commissions perçues : {format_fcfa(stats_groupe.get('commissions_collectees', 0))}",
        style_normal
    ))
    story.append(Spacer(1, 0.5*cm))

    # Section membres
    story.append(Paragraph("👥 Membres du Groupe", style_section))
    if membres:
        data_membres = [["#", "Nom Complet", "Téléphone", "Village", "Type"]]
        for i, m in enumerate(membres, 1):
            data_membres.append([
                str(i),
                f"{m['nom']} {m['prenom']}",
                m['telephone'],
                m['village'],
                m['type_membre']
            ])

        table_membres = Table(data_membres, colWidths=[1*cm, 4.5*cm, 3*cm, 3*cm, 3*cm])
        table_membres.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), TERRACOTTA),
            ('TEXTCOLOR', (0, 0), (-1, 0), BLANC),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [SABLE, BLANC]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(table_membres)
    story.append(Spacer(1, 0.5*cm))

    # Section historique des cotisations
    story.append(Paragraph("💰 Historique des Cotisations", style_section))
    if cotisations:
        data_cot = [["Date", "Membre", "Montant", "Commission", "Réf. MM", "Cycle"]]
        total_cotise = 0
        total_commission = 0
        for c in cotisations:
            data_cot.append([
                format_date(c['date_cotisation']),
                c.get('nom_membre', 'N/A'),
                format_fcfa(c['montant']),
                format_fcfa(c['commission_prelevee']),
                c.get('reference_mm', '-'),
                str(c.get('cycle_numero', 1))
            ])
            total_cotise += c['montant']
            total_commission += c['commission_prelevee']

        # Ligne totaux
        data_cot.append([
            "TOTAUX", "",
            format_fcfa(total_cotise),
            format_fcfa(total_commission),
            "", ""
        ])

        table_cot = Table(data_cot, colWidths=[2.5*cm, 4*cm, 2.5*cm, 2.5*cm, 2.5*cm, 1.5*cm])
        table_cot.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), VERT_ACACIA),
            ('TEXTCOLOR', (0, 0), (-1, 0), BLANC),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [SABLE, BLANC]),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#E8F5E9')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(table_cot)
    else:
        story.append(Paragraph("Aucune cotisation enregistrée pour ce groupe.", style_normal))

    # Pied de page
    story.append(Spacer(1, 1*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    story.append(Paragraph(
        "SAHEL PAY & AGRIFINANCE | Solution Fintech pour l'Extrême-Nord Cameroun | "
        "Document généré automatiquement — valeur officielle",
        ParagraphStyle('footer', fontSize=8, alignment=TA_CENTER, textColor=colors.grey)
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


# =============================================================================
# EXPORT EXCEL / CSV
# =============================================================================

def exporter_rapport_excel(stats, membres, credits, transactions):
    """
    Génère un rapport Excel multi-feuilles pour les réunions communautaires.
    Retourne le fichier Excel en bytes pour téléchargement Streamlit.
    """
    buffer = io.BytesIO()

    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:

        # Feuille 1 : Résumé général
        resume_data = {
            'Indicateur': [
                'Total Épargne Collectée',
                'Total Prêts Actifs',
                'Nombre de Membres',
                'Nombre de Crédits Actifs',
                'Taux de Remboursement (%)',
                'Commissions Tontine Collectées',
                'Date du rapport'
            ],
            'Valeur': [
                format_fcfa(stats.get('total_epargne', 0)),
                format_fcfa(stats.get('total_prets_actifs', 0)),
                stats.get('nb_membres', 0),
                stats.get('nb_credits_actifs', 0),
                f"{stats.get('taux_remboursement', 0):.1f}%",
                format_fcfa(stats.get('commissions_tontine', 0)),
                datetime.now().strftime('%d/%m/%Y %H:%M')
            ]
        }
        df_resume = pd.DataFrame(resume_data)
        df_resume.to_excel(writer, sheet_name='📊 Résumé', index=False)

        # Feuille 2 : Liste des membres
        if membres:
            df_membres = pd.DataFrame(membres)
            colonnes_membres = ['id', 'nom', 'prenom', 'telephone', 'village',
                                'type_membre', 'solde_total', 'epargne_totale', 'date_inscription']
            df_membres = df_membres[[c for c in colonnes_membres if c in df_membres.columns]]
            df_membres.columns = ['ID', 'Nom', 'Prénom', 'Téléphone', 'Village',
                                  'Type', 'Solde (FCFA)', 'Épargne (FCFA)', 'Date Inscription']
            df_membres.to_excel(writer, sheet_name='👥 Membres', index=False)

        # Feuille 3 : Crédits actifs
        if credits:
            df_credits = pd.DataFrame(credits)
            df_credits.to_excel(writer, sheet_name='💳 Crédits', index=False)

        # Feuille 4 : Transactions récentes
        if transactions:
            df_trans = pd.DataFrame(transactions)
            df_trans.to_excel(writer, sheet_name='💸 Transactions', index=False)

    buffer.seek(0)
    return buffer.getvalue()


def exporter_csv_membres(membres):
    """Exporte la liste des membres en CSV."""
    if not membres:
        return b""
    df = pd.DataFrame(membres)
    return df.to_csv(index=False, encoding='utf-8-sig').encode('utf-8-sig')


# =============================================================================
# CSS THÈME SAHEL
# =============================================================================

def get_sahel_css():
    """
    Retourne le CSS personnalisé pour le thème Sahel.
    Couleurs : Terracotta (#C1440E), Sable (#F5DEB3), Vert Acacia (#5C7A3E).
    Optimisé pour smartphones en plein soleil (contraste élevé, grande typographie).
    """
    return """
    <style>
    /* ===== IMPORTATION POLICE ===== */
    @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800&display=swap');

    /* ===== VARIABLES COULEURS SAHEL ===== */
    :root {
        --terracotta: #C1440E;
        --terracotta-light: #E8673A;
        --sable: #F5DEB3;
        --sable-dark: #E8C98C;
        --vert-acacia: #5C7A3E;
        --vert-clair: #7FA55A;
        --texte-sombre: #2C1810;
        --blanc-chaud: #FFFAF5;
    }

    /* ===== FOND GÉNÉRAL ===== */
    .stApp {
        background: linear-gradient(135deg, #FFFAF5 0%, #FFF5E6 100%);
        font-family: 'Nunito', sans-serif;
    }

    /* ===== EN-TÊTE PRINCIPAL ===== */
    .sahel-header {
        background: linear-gradient(135deg, var(--terracotta) 0%, var(--terracotta-light) 100%);
        color: white;
        padding: 20px 24px;
        border-radius: 16px;
        margin-bottom: 20px;
        box-shadow: 0 4px 20px rgba(193,68,14,0.3);
        text-align: center;
    }
    .sahel-header h1 {
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
        text-shadow: 1px 1px 3px rgba(0,0,0,0.3);
    }
    .sahel-header p {
        font-size: 1rem;
        margin: 6px 0 0 0;
        opacity: 0.9;
    }

    /* ===== CARTES MÉTRIQUES ===== */
    .metric-card {
        background: white;
        border-left: 5px solid var(--terracotta);
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 12px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.08);
        transition: transform 0.2s;
    }
    .metric-card:hover { transform: translateY(-2px); }
    .metric-card.vert { border-left-color: var(--vert-acacia); }
    .metric-card.sable { border-left-color: var(--sable-dark); background: #FFFDF5; }
    .metric-card .label {
        font-size: 0.85rem;
        color: #666;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-card .value {
        font-size: 1.6rem;
        font-weight: 800;
        color: var(--terracotta);
        margin: 4px 0 0 0;
    }
    .metric-card.vert .value { color: var(--vert-acacia); }

    /* ===== BOUTONS PERSONNALISÉS ===== */
    .stButton > button {
        background: linear-gradient(135deg, var(--terracotta) 0%, var(--terracotta-light) 100%);
        color: white;
        border: none;
        border-radius: 10px;
        font-weight: 700;
        font-size: 1rem;
        padding: 10px 20px;
        transition: all 0.3s;
        box-shadow: 0 3px 10px rgba(193,68,14,0.3);
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 5px 15px rgba(193,68,14,0.4);
    }

    /* ===== SIDEBAR ===== */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #2C1810 0%, #4A2515 100%);
    }
    [data-testid="stSidebar"] .stMarkdown,
    [data-testid="stSidebar"] label {
        color: var(--sable) !important;
    }

    /* ===== ONGLETS ===== */
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(193,68,14,0.08);
        border-radius: 12px;
        padding: 4px;
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        font-weight: 700;
        font-size: 0.9rem;
        color: var(--terracotta);
    }
    .stTabs [aria-selected="true"] {
        background: var(--terracotta) !important;
        color: white !important;
    }

    /* ===== SIMULATEUR USSD ===== */
    .ussd-screen {
        background: #1A1A2E;
        color: #00FF41;
        font-family: 'Courier New', monospace;
        font-size: 1.1rem;
        padding: 24px;
        border-radius: 20px;
        border: 3px solid #333;
        min-height: 300px;
        line-height: 1.8;
        box-shadow: 0 0 30px rgba(0,255,65,0.1), inset 0 0 20px rgba(0,0,0,0.5);
        white-space: pre-wrap;
    }

    /* ===== SIMULATEUR WHATSAPP ===== */
    .whatsapp-container {
        background: #ECE5DD;
        border-radius: 16px;
        padding: 16px;
        min-height: 400px;
        background-image: url("data:image/svg+xml,%3Csvg opacity='0.05' xmlns='http://www.w3.org/2000/svg'%3E%3C/svg%3E");
    }
    .whatsapp-header {
        background: #075E54;
        color: white;
        padding: 12px 16px;
        border-radius: 12px 12px 0 0;
        font-weight: 700;
        margin: -16px -16px 16px -16px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .msg-bot {
        background: white;
        border-radius: 0 12px 12px 12px;
        padding: 10px 14px;
        margin: 8px 40px 8px 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        max-width: 75%;
        font-size: 0.95rem;
        line-height: 1.5;
    }
    .msg-user {
        background: #DCF8C6;
        border-radius: 12px 0 12px 12px;
        padding: 10px 14px;
        margin: 8px 0 8px 40px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        max-width: 75%;
        text-align: right;
        font-size: 0.95rem;
        margin-left: auto;
    }

    /* ===== ALERTES ===== */
    .alerte-retard {
        background: linear-gradient(135deg, #FF6B6B, #FF8E53);
        color: white;
        padding: 14px 18px;
        border-radius: 12px;
        margin: 8px 0;
        font-weight: 700;
        box-shadow: 0 3px 10px rgba(255,107,107,0.3);
    }

    /* ===== RESPONSIVE MOBILE ===== */
    @media (max-width: 640px) {
        .sahel-header h1 { font-size: 1.4rem; }
        .metric-card .value { font-size: 1.3rem; }
        .stButton > button { width: 100%; margin: 4px 0; }
        .ussd-screen { font-size: 0.95rem; }
    }

    /* ===== TABLEAUX ===== */
    .dataframe {
        border-radius: 10px !important;
        overflow: hidden;
        box-shadow: 0 2px 12px rgba(0,0,0,0.08);
    }
    .dataframe thead tr th {
        background: var(--terracotta) !important;
        color: white !important;
        font-weight: 700 !important;
    }

    /* ===== INPUT FIELDS ===== */
    .stTextInput > div > div > input,
    .stSelectbox > div > div,
    .stNumberInput > div > div > input {
        border-radius: 10px;
        border: 2px solid #E0D0C0;
        font-size: 1rem;
    }
    .stTextInput > div > div > input:focus {
        border-color: var(--terracotta);
        box-shadow: 0 0 0 2px rgba(193,68,14,0.2);
    }

    /* ===== SECTION TITLES ===== */
    .section-title {
        color: var(--terracotta);
        font-size: 1.3rem;
        font-weight: 800;
        border-bottom: 3px solid var(--sable-dark);
        padding-bottom: 8px;
        margin: 20px 0 16px 0;
    }

    /* ===== HIDE DEFAULT STREAMLIT ELEMENTS ===== */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """


def carte_metrique_html(icone, label, valeur, couleur="terracotta"):
    """
    Génère une carte métrique HTML personnalisée avec le thème Sahel.
    Utilisation : st.markdown(carte_metrique_html(...), unsafe_allow_html=True)
    """
    return f"""
    <div class="metric-card {couleur if couleur != 'terracotta' else ''}">
        <div class="label">{icone} {label}</div>
        <div class="value">{valeur}</div>
    </div>
    """


def header_sahel_html(titre, sous_titre=""):
    """Génère l'en-tête principal de l'application."""
    return f"""
    <div class="sahel-header">
        <h1>🌾 {titre}</h1>
        <p>{sous_titre}</p>
    </div>
    """


# =============================================================================
# LOGIQUE USSD SIMULATEUR
# =============================================================================

class SimulateurUSSD:
    """
    Simule un menu USSD (*123#) hiérarchique pour SAHEL PAY.
    Chaque état du menu est représenté par une clé string.
    Les données entrées par l'utilisateur sont persistées en base de données.
    """

    # Définition des menus USSD
    MENUS = {
        'accueil': """Bienvenue sur SAHEL PAY
━━━━━━━━━━━━━━━━━━━
1. Mon Solde
2. Épargne Récolte
3. Tontine
4. Crédit
5. Paiement
━━━━━━━━━━━━━━━━━━━
Tapez votre choix :""",

        'epargne': """ÉPARGNE RÉCOLTE
━━━━━━━━━━━━━━━━━━━
1. Déposer 500 FCFA
2. Déposer 1 000 FCFA
3. Déposer 2 000 FCFA
4. Consulter solde
5. Retour
━━━━━━━━━━━━━━━━━━━
Tapez votre choix :""",

        'credit': """CRÉDIT AGRICOLE
━━━━━━━━━━━━━━━━━━━
1. Demander crédit agricole
2. Demander crédit élevage
3. Mes remboursements
4. Retour
━━━━━━━━━━━━━━━━━━━
Tapez votre choix :""",

        'paiement': """PAIEMENT MARCHÉ
━━━━━━━━━━━━━━━━━━━
1. Virement vers membre
2. Payer fournisseur
3. Historique
4. Retour
━━━━━━━━━━━━━━━━━━━
Tapez votre choix :""",
    }

    @staticmethod
    def get_etat_initial():
        """Retourne l'état initial du simulateur USSD."""
        return {
            'menu': 'accueil',
            'historique': [],
            'membre_id': None,
            'attente_input': None,
            'affichage': SimulateurUSSD.MENUS['accueil']
        }

    @staticmethod
    def traiter_input(etat, choix, membre_id=None):
        """
        Traite l'entrée utilisateur et retourne le nouvel état du menu.
        C'est la logique de navigation USSD.
        """
        import database as db

        etat['historique'].append(choix)
        if membre_id:
            etat['membre_id'] = membre_id

        menu_actuel = etat.get('menu', 'accueil')
        attente = etat.get('attente_input')

        # Menu principal
        if menu_actuel == 'accueil':
            if choix == '1':  # Solde
                if etat['membre_id']:
                    membre = db.get_membre_by_id(etat['membre_id'])
                    if membre:
                        etat['affichage'] = f"""MON COMPTE
━━━━━━━━━━━━━━━━━━━
Nom : {membre['nom']} {membre['prenom']}
Solde total : {format_fcfa(membre['solde_total'])}
Épargne : {format_fcfa(membre['epargne_totale'])}
━━━━━━━━━━━━━━━━━━━
0. Retour"""
                else:
                    etat['affichage'] = "Sélectionnez un membre\ndans le panneau.\n\n0. Retour"
            elif choix == '2':
                etat['menu'] = 'epargne'
                etat['affichage'] = SimulateurUSSD.MENUS['epargne']
            elif choix == '3':
                etat['menu'] = 'tontine_info'
                etat['affichage'] = "TONTINE\n━━━━━━━━━━━━━━━━━━━\nFonctionnalité disponible\nvia l'interface web.\n\n0. Retour"
            elif choix == '4':
                etat['menu'] = 'credit'
                etat['affichage'] = SimulateurUSSD.MENUS['credit']
            elif choix == '5':
                etat['menu'] = 'paiement'
                etat['affichage'] = SimulateurUSSD.MENUS['paiement']
            elif choix == '0':
                etat['menu'] = 'accueil'
                etat['affichage'] = SimulateurUSSD.MENUS['accueil']

        # Menu Épargne
        elif menu_actuel == 'epargne':
            montants = {'1': 500, '2': 1000, '3': 2000}
            if choix in montants and etat['membre_id']:
                montant = montants[choix]
                succes, msg = db.faire_depot_epargne(etat['membre_id'], montant, "USSD-SIM")
                etat['affichage'] = f"""DÉPÔT ÉPARGNE
━━━━━━━━━━━━━━━━━━━
{msg}
Montant : {format_fcfa(montant)}
━━━━━━━━━━━━━━━━━━━
0. Menu principal"""
            elif choix == '4' and etat['membre_id']:
                membre = db.get_membre_by_id(etat['membre_id'])
                etat['affichage'] = f"""MON ÉPARGNE
━━━━━━━━━━━━━━━━━━━
Solde épargne :
{format_fcfa(membre['epargne_totale'])}
━━━━━━━━━━━━━━━━━━━
0. Retour"""
            elif choix == '5' or choix == '0':
                etat['menu'] = 'accueil'
                etat['affichage'] = SimulateurUSSD.MENUS['accueil']
            else:
                etat['affichage'] = "⚠️ Sélectionnez un membre\ndans le panneau.\n\n0. Retour"

        # Menu Crédit
        elif menu_actuel == 'credit':
            if choix == '1':
                etat['affichage'] = """CRÉDIT AGRICOLE
━━━━━━━━━━━━━━━━━━━
Votre plafond = 2x
votre épargne.
Durée : 6 à 12 mois
Différé : 3 mois

Demande via l'appli web
pour validation admin.
━━━━━━━━━━━━━━━━━━━
0. Retour"""
            elif choix == '2':
                etat['affichage'] = """CRÉDIT ÉLEVAGE
━━━━━━━━━━━━━━━━━━━
Types : Bovin/Ovin/
Caprin/Volaille
Durée : 3 à 8 mois
Remb. fin de cycle

Demande via l'appli web
pour validation admin.
━━━━━━━━━━━━━━━━━━━
0. Retour"""
            elif choix == '3' and etat['membre_id']:
                credits = db.get_credits_membre(etat['membre_id'])
                actifs = [c for c in credits if c['statut'] == 'accorde']
                if actifs:
                    c = actifs[0]
                    etat['affichage'] = f"""MES CRÉDITS
━━━━━━━━━━━━━━━━━━━
Type : {c['type_credit'].upper()}
Montant : {format_fcfa(c['montant_accorde'])}
Solde restant :
{format_fcfa(c['solde_restant'])}
━━━━━━━━━━━━━━━━━━━
0. Retour"""
                else:
                    etat['affichage'] = "Aucun crédit actif.\n\n0. Retour"
            elif choix == '4' or choix == '0':
                etat['menu'] = 'accueil'
                etat['affichage'] = SimulateurUSSD.MENUS['accueil']

        # Retour au menu principal depuis n'importe quel état
        if choix == '0' and menu_actuel not in ('accueil', 'epargne', 'credit', 'paiement'):
            etat['menu'] = 'accueil'
            etat['affichage'] = SimulateurUSSD.MENUS['accueil']

        return etat


# =============================================================================
# LOGIQUE WHATSAPP SIMULATEUR
# =============================================================================

def traiter_message_whatsapp(commande, membre_id=None):
    """
    Traite les commandes WhatsApp prédéfinies et retourne une réponse.
    Effectue les actions réelles sur la base de données.
    """
    import database as db

    commande = commande.lower().strip()

    if not membre_id:
        return "⚠️ Veuillez sélectionner un membre dans le panneau gauche.", False

    membre = db.get_membre_by_id(membre_id)
    if not membre:
        return "❌ Membre introuvable.", False

    # COMMANDE : Solde
    if commande in ['mon solde', 'solde', 'balance']:
        return (f"💰 *Votre Compte SAHEL PAY*\n\n"
                f"Bonjour {membre['prenom']} !\n\n"
                f"✅ Solde total : *{format_fcfa(membre['solde_total'])}*\n"
                f"🌾 Épargne Récolte : *{format_fcfa(membre['epargne_totale'])}*\n"
                f"📅 Plafond crédit : *{format_fcfa(membre['epargne_totale'] * 2)}*"), False

    # COMMANDE : Dépôt 500
    elif commande in ['déposer 500', 'deposer 500', 'epargne 500']:
        succes, msg = db.faire_depot_epargne(membre_id, 500, "WA-SIM")
        if succes:
            return f"✅ *Dépôt confirmé !*\n\nMontant : *500 FCFA*\nNouveau solde épargne : *{format_fcfa(db.get_membre_by_id(membre_id)['epargne_totale'])}*", True
        return f"❌ {msg}", False

    # COMMANDE : Dépôt 1000
    elif commande in ['déposer 1000', 'deposer 1000', 'epargne 1000']:
        succes, msg = db.faire_depot_epargne(membre_id, 1000, "WA-SIM")
        if succes:
            return f"✅ *Dépôt confirmé !*\n\nMontant : *1 000 FCFA*\nNouveau solde épargne : *{format_fcfa(db.get_membre_by_id(membre_id)['epargne_totale'])}*", True
        return f"❌ {msg}", False

    # COMMANDE : Dépôt 2000
    elif commande in ['déposer 2000', 'deposer 2000', 'epargne 2000']:
        succes, msg = db.faire_depot_epargne(membre_id, 2000, "WA-SIM")
        if succes:
            return f"✅ *Dépôt confirmé !*\n\nMontant : *2 000 FCFA*\nNouveau solde épargne : *{format_fcfa(db.get_membre_by_id(membre_id)['epargne_totale'])}*", True
        return f"❌ {msg}", False

    # COMMANDE : Remboursement
    elif 'rembourser' in commande:
        # Extraire le montant de la commande "rembourser X FCFA"
        import re
        montants = re.findall(r'\d+', commande)
        if montants:
            montant = int(montants[0])
            credits = db.get_credits_membre(membre_id)
            credit_actif = next((c for c in credits if c['statut'] == 'accorde'), None)
            if credit_actif:
                echeancier = db.get_echeancier_credit(credit_actif['id'])
                echeance_due = next((e for e in echeancier if e['statut'] in ('en_attente', 'retard')), None)
                if echeance_due:
                    succes, msg = db.payer_echeance(echeance_due['id'], montant, "WA-SIM")
                    return (f"{'✅' if succes else '❌'} *Remboursement*\n\n{msg}\n"
                            f"Solde restant crédit : *{format_fcfa(db.get_credits_membre(membre_id)[0]['solde_restant'])}*"), succes
                return "ℹ️ Aucune échéance due pour le moment.", False
            return "ℹ️ Aucun crédit actif.", False
        return "❓ Format : *Rembourser 5000 FCFA*", False

    # COMMANDE : Mes crédits
    elif commande in ['mes crédits', 'mes credits', 'credit']:
        credits = db.get_credits_membre(membre_id)
        actifs = [c for c in credits if c['statut'] in ('accorde', 'en_retard')]
        if actifs:
            c = actifs[0]
            return (f"💳 *Mes Crédits SAHEL PAY*\n\n"
                    f"Type : {c['type_credit'].upper()}\n"
                    f"Montant accordé : *{format_fcfa(c['montant_accorde'])}*\n"
                    f"Solde restant : *{format_fcfa(c['solde_restant'])}*\n"
                    f"Statut : {statut_badge(c['statut'])}"), False
        return "ℹ️ Vous n'avez aucun crédit actif.\n\nPour demander un crédit, visitez l'application.", False

    # COMMANDE : Aide
    elif commande in ['aide', 'help', 'menu']:
        return ("🌾 *SAHEL PAY - Commandes disponibles :*\n\n"
                "• *Mon solde* - Voir votre compte\n"
                "• *Déposer 500* - Épargner 500 FCFA\n"
                "• *Déposer 1000* - Épargner 1 000 FCFA\n"
                "• *Déposer 2000* - Épargner 2 000 FCFA\n"
                "• *Mes crédits* - Voir vos prêts\n"
                "• *Rembourser 5000 FCFA* - Payer une échéance\n"
                "• *Aide* - Ce menu"), False

    else:
        return ("❓ Commande non reconnue.\n\nTapez *Aide* pour voir les commandes disponibles.\n\n"
                "Ou appelez le *#123# SAHEL PAY*"), False
