"""
=============================================================================
SAHEL PAY & AGRIFINANCE - Application Principale (app.py)
=============================================================================
Point d'entrée de l'application Streamlit.
Lance l'interface avec tous les modules : Membres, Épargne, Tontine,
Crédit, Paiement, Simulateurs USSD/WhatsApp, Dashboard Admin.
=============================================================================
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import sys
import os

# Ajouter le répertoire courant au path Python
sys.path.insert(0, os.path.dirname(__file__))

import database as db
import utils as ut

# =============================================================================
# CONFIGURATION DE LA PAGE STREAMLIT
# =============================================================================

st.set_page_config(
    page_title="SAHEL PAY & AGRIFINANCE",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'About': "SAHEL PAY & AGRIFINANCE — Solution Fintech pour l'Extrême-Nord Cameroun"
    }
)

# Initialisation de la base de données au premier lancement
db.init_database()

# Injection du CSS thème Sahel
st.markdown(ut.get_sahel_css(), unsafe_allow_html=True)


# =============================================================================
# INITIALISATION DES ÉTATS STREAMLIT (Session State)
# =============================================================================

if 'admin_connecte' not in st.session_state:
    st.session_state.admin_connecte = False

if 'ussd_etat' not in st.session_state:
    st.session_state.ussd_etat = ut.SimulateurUSSD.get_etat_initial()

if 'wa_historique' not in st.session_state:
    st.session_state.wa_historique = []

if 'wa_membre_id' not in st.session_state:
    st.session_state.wa_membre_id = None


# =============================================================================
# BARRE LATÉRALE (Navigation + Sélection membre)
# =============================================================================

with st.sidebar:
    # Logo et titre
    st.markdown("""
    <div style="text-align:center; padding: 10px 0 20px 0;">
        <div style="font-size:2.5rem;">🌾</div>
        <div style="color:#F5DEB3; font-size:1.1rem; font-weight:800;">SAHEL PAY</div>
        <div style="color:#C1440E; font-size:0.75rem;">AGRIFINANCE MVP</div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # Menu de navigation principal
    page = st.selectbox(
        "📱 Navigation",
        options=[
            "🏠 Accueil",
            "👥 Membres & KYC",
            "🌾 Épargne Récolte",
            "🤝 Tontine Digitale",
            "💳 Crédit Agricole & Élevage",
            "🛒 Paiement Marché",
            "📡 Simulateur d'Accès",
            "📊 Dashboard Admin"
        ],
        label_visibility="visible"
    )

    st.divider()

    # Sélection rapide du membre actif
    st.markdown("<span style='color:#F5DEB3; font-weight:700;'>👤 Membre Actif</span>", unsafe_allow_html=True)
    membres = db.get_tous_membres()

    if membres:
        options_membres = {f"{m['prenom']} {m['nom']} ({m['telephone']})": m['id'] for m in membres}
        choix_membre = st.selectbox(
            "Sélectionner",
            options=list(options_membres.keys()),
            label_visibility="collapsed"
        )
        membre_actif_id = options_membres[choix_membre]
        membre_actif = db.get_membre_by_id(membre_actif_id)

        # Affichage rapide du solde dans la sidebar
        st.markdown(f"""
        <div style="background:rgba(193,68,14,0.2); border-radius:10px; padding:12px; margin-top:8px; text-align:center;">
            <div style="color:#F5DEB3; font-size:0.75rem;">Solde Total</div>
            <div style="color:#FFD700; font-size:1.2rem; font-weight:800;">{ut.format_fcfa(membre_actif['solde_total'])}</div>
            <div style="color:#C1440E; font-size:0.7rem;">Épargne: {ut.format_fcfa(membre_actif['epargne_totale'])}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        membre_actif_id = None
        membre_actif = None
        st.info("Aucun membre. Commencez par en créer un.")

    st.divider()

    # Zone connexion Admin
    st.markdown("<span style='color:#F5DEB3; font-weight:700;'>🔐 Espace Admin</span>", unsafe_allow_html=True)
    if not st.session_state.admin_connecte:
        pwd = st.text_input("Mot de passe admin", type="password", label_visibility="collapsed", placeholder="Mot de passe admin")
        if st.button("Se connecter"):
            if pwd == "saheladmin2025":
                st.session_state.admin_connecte = True
                st.success("✅ Connecté !")
                st.rerun()
            else:
                st.error("❌ Mot de passe incorrect")
    else:
        st.markdown("<div style='color:#90EE90; font-size:0.85rem;'>✅ Admin connecté</div>", unsafe_allow_html=True)
        if st.button("🚪 Déconnexion"):
            st.session_state.admin_connecte = False
            st.rerun()


# =============================================================================
# PAGE : ACCUEIL
# =============================================================================

if page == "🏠 Accueil":
    st.markdown(ut.header_sahel_html(
        "SAHEL PAY & AGRIFINANCE",
        "Solution Fintech pour les agriculteurs, éleveurs et commerçants de l'Extrême-Nord Cameroun"
    ), unsafe_allow_html=True)

    # Statistiques rapides
    stats = db.get_stats_globales()
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(ut.carte_metrique_html("💰", "Épargne Collectée", ut.format_fcfa(stats['total_epargne'])), unsafe_allow_html=True)
    with col2:
        st.markdown(ut.carte_metrique_html("💳", "Prêts Actifs", ut.format_fcfa(stats['total_prets_actifs']), "vert"), unsafe_allow_html=True)
    with col3:
        st.markdown(ut.carte_metrique_html("👥", "Membres Inscrits", str(stats['nb_membres']), "sable"), unsafe_allow_html=True)
    with col4:
        st.markdown(ut.carte_metrique_html("📈", "Taux Remboursement", f"{stats['taux_remboursement']:.1f}%", "vert"), unsafe_allow_html=True)

    st.divider()

    # Présentation des modules
    st.markdown('<div class="section-title">🚀 Nos Services</div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("🌾 **Épargne Récolte**\nÉpargne hebdomadaire avec déblocage saisonnier à la campagne agricole.")
        st.info("🤝 **Tontine Digitale**\nGroupes de cotisation avec caisse virtuelle et commission automatique.")
    with col2:
        st.success("💳 **Crédit Agricole**\nPrêt jusqu'à 2x votre épargne avec différé de 3 mois.")
        st.success("🐄 **Crédit Élevage**\nFinancement Bovin/Ovin/Caprin/Volaille, remboursement fin de cycle.")
    with col3:
        st.warning("🛒 **Paiement Marché**\nVirement entre membres et paiement groupé d'intrants agricoles.")
        st.warning("📡 **Accès Multi-Canal**\nSimulateurs USSD (*123#) et WhatsApp pour zones sans internet.")

    # Graphique rapide si données disponibles
    if stats['depots_mensuels']:
        st.divider()
        st.markdown('<div class="section-title">📈 Activité Récente</div>', unsafe_allow_html=True)
        df_dep = pd.DataFrame(stats['depots_mensuels'])
        if not df_dep.empty:
            fig = px.bar(df_dep, x='mois', y='total', title="Dépôts d'épargne par mois",
                        color_discrete_sequence=['#C1440E'], labels={'mois': 'Mois', 'total': 'FCFA'})
            fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)


# =============================================================================
# PAGE : MEMBRES & KYC
# =============================================================================

elif page == "👥 Membres & KYC":
    st.markdown(ut.header_sahel_html("Membres & KYC Simplifié", "Inscription et gestion des membres"), unsafe_allow_html=True)

    tab_liste, tab_inscription, tab_profil = st.tabs(["📋 Liste des Membres", "➕ Nouveau Membre", "👤 Profil Membre"])

    # --- Onglet Liste ---
    with tab_liste:
        st.markdown('<div class="section-title">👥 Membres Inscrits</div>', unsafe_allow_html=True)
        membres = db.get_tous_membres()
        if membres:
            df = pd.DataFrame(membres)
            df_affichage = df[['id', 'nom', 'prenom', 'telephone', 'village', 'type_membre', 'epargne_totale', 'solde_total']].copy()
            df_affichage.columns = ['ID', 'Nom', 'Prénom', 'Téléphone', 'Village', 'Type', 'Épargne (FCFA)', 'Solde (FCFA)']
            df_affichage['Épargne (FCFA)'] = df_affichage['Épargne (FCFA)'].apply(lambda x: f"{x:,.0f}")
            df_affichage['Solde (FCFA)'] = df_affichage['Solde (FCFA)'].apply(lambda x: f"{x:,.0f}")
            st.dataframe(df_affichage, use_container_width=True, hide_index=True)

            # Export CSV
            csv = ut.exporter_csv_membres(membres)
            st.download_button("📥 Exporter CSV", csv, "membres_sahel_pay.csv", "text/csv")
        else:
            st.info("Aucun membre inscrit pour le moment.")

    # --- Onglet Inscription ---
    with tab_inscription:
        st.markdown('<div class="section-title">➕ Inscrire un Nouveau Membre</div>', unsafe_allow_html=True)
        with st.form("form_inscription"):
            col1, col2 = st.columns(2)
            with col1:
                nom = st.text_input("Nom de famille *", placeholder="ex: MOUSSA")
                telephone = st.text_input("Téléphone * (Orange/MTN)", placeholder="ex: 6XX XXX XXX")
                type_membre = st.selectbox("Type de membre *", ["Agriculteur", "Éleveur", "Commerçant", "Femme"])
            with col2:
                prenom = st.text_input("Prénom *", placeholder="ex: Ibrahim")
                village = st.text_input("Village / Quartier *", placeholder="ex: Dougoi, Maroua")

            submitted = st.form_submit_button("✅ Inscrire le Membre", use_container_width=True)

            if submitted:
                if nom and prenom and telephone and village:
                    succes, msg = db.creer_membre(nom.upper(), prenom.capitalize(), telephone, village, type_membre)
                    if succes:
                        st.success(msg)
                        st.balloons()
                    else:
                        st.error(msg)
                else:
                    st.error("Veuillez remplir tous les champs obligatoires (*)")

    # --- Onglet Profil ---
    with tab_profil:
        if membre_actif:
            st.markdown(f'<div class="section-title">👤 Profil de {membre_actif["prenom"]} {membre_actif["nom"]}</div>', unsafe_allow_html=True)

            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(ut.carte_metrique_html("💰", "Solde Total", ut.format_fcfa(membre_actif['solde_total'])), unsafe_allow_html=True)
            with col2:
                st.markdown(ut.carte_metrique_html("🌾", "Épargne Récolte", ut.format_fcfa(membre_actif['epargne_totale']), "vert"), unsafe_allow_html=True)
            with col3:
                plafond_credit = membre_actif['epargne_totale'] * 2
                st.markdown(ut.carte_metrique_html("💳", "Plafond Crédit", ut.format_fcfa(plafond_credit), "sable"), unsafe_allow_html=True)

            st.divider()
            # Infos personnelles
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"📱 **Téléphone :** {membre_actif['telephone']}")
                st.write(f"🏘️ **Village :** {membre_actif['village']}")
            with col2:
                st.write(f"🧑‍🌾 **Type :** {membre_actif['type_membre']}")
                st.write(f"📅 **Inscrit le :** {ut.format_date(membre_actif['date_inscription'])}")

            # Crédits en cours
            credits = db.get_credits_membre(membre_actif_id)
            actifs = [c for c in credits if c['statut'] in ('accorde', 'en_retard')]
            if actifs:
                st.divider()
                st.markdown("**💳 Crédits en cours :**")
                for c in actifs:
                    retard = "🔴 EN RETARD" if c['statut'] == 'en_retard' else "✅ En cours"
                    st.warning(f"{retard} | {c['type_credit'].upper()} | {ut.format_fcfa(c['montant_accorde'])} | Restant: {ut.format_fcfa(c['solde_restant'])}")
        else:
            st.info("Sélectionnez un membre dans la barre latérale gauche.")


# =============================================================================
# PAGE : ÉPARGNE RÉCOLTE
# =============================================================================

elif page == "🌾 Épargne Récolte":
    st.markdown(ut.header_sahel_html("Épargne Récolte", "Épargnez chaque semaine, récoltez en saison !"), unsafe_allow_html=True)

    if not membre_actif:
        st.warning("⚠️ Sélectionnez un membre dans la barre latérale.")
        st.stop()

    # Affichage solde épargne
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(ut.carte_metrique_html("🌾", "Mon Épargne", ut.format_fcfa(membre_actif['epargne_totale'])), unsafe_allow_html=True)
    with col2:
        st.markdown(ut.carte_metrique_html("💰", "Solde Total", ut.format_fcfa(membre_actif['solde_total']), "vert"), unsafe_allow_html=True)
    with col3:
        saison_active = db.get_parametre('saison_retrait_active') == 'true'
        statut_saison = "🟢 OUVERTE" if saison_active else "🔴 FERMÉE"
        st.markdown(ut.carte_metrique_html("📅", "Saison Retrait", statut_saison, "sable"), unsafe_allow_html=True)

    tab_depot, tab_retrait, tab_historique = st.tabs(["💵 Déposer", "🏦 Retirer", "📋 Historique"])

    # --- Dépôt ---
    with tab_depot:
        st.markdown('<div class="section-title">💵 Nouveau Dépôt d\'Épargne</div>', unsafe_allow_html=True)
        st.info(f"Membre : **{membre_actif['prenom']} {membre_actif['nom']}** | Village: {membre_actif['village']}")

        with st.form("form_depot"):
            col1, col2 = st.columns(2)
            with col1:
                # Montants prédéfinis (hebdomadaires recommandés)
                montant_choix = st.radio(
                    "Montant du dépôt",
                    options=[500, 1000, 2000],
                    format_func=lambda x: f"💵 {x:,} FCFA".replace(",", " "),
                    horizontal=True
                )
                montant_libre = st.number_input("Ou saisir un montant libre (FCFA)", min_value=0, step=500, value=0)
            with col2:
                reference_mm = st.text_input("Référence Mobile Money", placeholder="ex: OrangeMoney-2024112345")
                commentaire = st.text_input("Commentaire (optionnel)", placeholder="ex: Dépôt semaine 45")

            submitted = st.form_submit_button("✅ Confirmer le Dépôt", use_container_width=True)
            if submitted:
                montant_final = montant_libre if montant_libre > 0 else montant_choix
                succes, msg = db.faire_depot_epargne(membre_actif_id, montant_final, reference_mm, commentaire)
                if succes:
                    st.success(msg)
                    membre_actif = db.get_membre_by_id(membre_actif_id)
                    st.info(f"💰 Nouveau solde épargne : **{ut.format_fcfa(membre_actif['epargne_totale'])}**")
                    st.rerun()
                else:
                    st.error(msg)

    # --- Retrait ---
    with tab_retrait:
        st.markdown('<div class="section-title">🏦 Retrait Saisonnier</div>', unsafe_allow_html=True)

        saison_active = db.get_parametre('saison_retrait_active') == 'true'
        date_debut = db.get_parametre('date_debut_saison')
        date_fin = db.get_parametre('date_fin_saison')

        if not saison_active:
            st.error(f"🔒 **Retraits bloqués** — Hors période de campagne agricole.\n\nOuverture prévue : {ut.format_date(date_debut)} → {ut.format_date(date_fin)}")

        # L'admin peut forcer le retrait même hors saison
        admin_override = st.session_state.admin_connecte and st.checkbox("🔐 Autorisation Admin (retrait hors saison)", value=False, disabled=not st.session_state.admin_connecte)

        if saison_active or admin_override:
            with st.form("form_retrait"):
                montant_retrait = st.number_input(
                    f"Montant à retirer (max {ut.format_fcfa(membre_actif['epargne_totale'])})",
                    min_value=0.0,
                    max_value=float(membre_actif['epargne_totale']),
                    step=500.0,
                    value=float(membre_actif['epargne_totale'])
                )
                ref_mm = st.text_input("Référence Mobile Money du retrait")
                submitted = st.form_submit_button("🏦 Confirmer le Retrait", use_container_width=True)
                if submitted:
                    succes, msg = db.faire_retrait_epargne(membre_actif_id, montant_retrait, ref_mm, admin_override)
                    if succes:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        # Paramétrage saison (admin uniquement)
        if st.session_state.admin_connecte:
            with st.expander("⚙️ Paramétrage Saison Agricole (Admin)"):
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🟢 Ouvrir la saison de retrait"):
                        db.set_parametre('saison_retrait_active', 'true')
                        st.success("Saison de retrait ouverte !")
                        st.rerun()
                with col2:
                    if st.button("🔴 Fermer la saison de retrait"):
                        db.set_parametre('saison_retrait_active', 'false')
                        st.success("Saison de retrait fermée.")
                        st.rerun()

    # --- Historique ---
    with tab_historique:
        st.markdown('<div class="section-title">📋 Historique des Transactions</div>', unsafe_allow_html=True)
        transactions = db.get_historique_epargne(membre_actif_id)
        if transactions:
            df = pd.DataFrame(transactions)
            df['date_transaction'] = df['date_transaction'].apply(ut.format_date)
            df['montant'] = df['montant'].apply(lambda x: f"{x:,.0f} FCFA".replace(",", " "))
            df['type_transaction'] = df['type_transaction'].apply(
                lambda x: "💵 Dépôt" if x == 'depot' else "🏦 Retrait"
            )
            df_affichage = df[['date_transaction', 'type_transaction', 'montant', 'reference_mm', 'commentaire']].copy()
            df_affichage.columns = ['Date', 'Type', 'Montant', 'Réf. MM', 'Commentaire']
            st.dataframe(df_affichage, use_container_width=True, hide_index=True)
        else:
            st.info("Aucune transaction d'épargne pour ce membre.")


# =============================================================================
# PAGE : TONTINE DIGITALE
# =============================================================================

elif page == "🤝 Tontine Digitale":
    st.markdown(ut.header_sahel_html("Tontine Digitale", "Groupes d'épargne solidaire avec caisse virtuelle"), unsafe_allow_html=True)

    tab_groupes, tab_creer, tab_cotiser, tab_rapport = st.tabs([
        "👥 Groupes", "➕ Créer Groupe", "💰 Cotiser", "📄 Rapport PDF"
    ])

    # --- Liste des groupes ---
    with tab_groupes:
        st.markdown('<div class="section-title">👥 Groupes de Tontine Actifs</div>', unsafe_allow_html=True)
        groupes = db.get_groupes_tontine()
        if groupes:
            for g in groupes:
                with st.expander(f"🤝 {g['nom_groupe']} — Caisse: {ut.format_fcfa(g['caisse_virtuelle'])} | Commission: {g['commission_pct']}%"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Caisse virtuelle", ut.format_fcfa(g['caisse_virtuelle']))
                    with col2:
                        st.metric("Commissions collectées", ut.format_fcfa(g['commissions_collectees']))
                    with col3:
                        st.metric("Cotisation/cycle", ut.format_fcfa(g['montant_cotisation']))

                    # Membres du groupe
                    membres_groupe = db.get_membres_groupe(g['id'])
                    if membres_groupe:
                        st.markdown("**Membres :**")
                        noms = [f"{m['prenom']} {m['nom']}" for m in membres_groupe]
                        st.markdown(" | ".join(noms))

                    # Ajouter un membre
                    if membre_actif and st.button(f"➕ Ajouter membre au groupe", key=f"add_{g['id']}"):
                        succes, msg = db.ajouter_membre_groupe(g['id'], membre_actif_id)
                        if succes:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.warning(msg)
        else:
            st.info("Aucun groupe de tontine créé pour le moment.")

    # --- Créer un groupe ---
    with tab_creer:
        st.markdown('<div class="section-title">➕ Créer un Nouveau Groupe</div>', unsafe_allow_html=True)
        with st.form("form_tontine"):
            col1, col2 = st.columns(2)
            with col1:
                nom_groupe = st.text_input("Nom du groupe *", placeholder="ex: Groupe des Femmes Maraîchères")
                montant_cotisation = st.number_input("Montant de cotisation (FCFA) *", min_value=500, step=500, value=2000)
                commission_pct = st.slider("Commission plateforme (%)", min_value=2.0, max_value=5.0, value=3.0, step=0.5)
            with col2:
                description = st.text_area("Description", placeholder="Objectif du groupe, règles...")
                frequence = st.selectbox("Fréquence", ["hebdomadaire", "mensuel"])

            submitted = st.form_submit_button("✅ Créer le Groupe", use_container_width=True)
            if submitted and nom_groupe and membre_actif:
                succes, msg = db.creer_groupe_tontine(
                    nom_groupe, description, membre_actif_id,
                    commission_pct, montant_cotisation, frequence
                )
                if succes:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # --- Cotiser ---
    with tab_cotiser:
        st.markdown('<div class="section-title">💰 Enregistrer une Cotisation</div>', unsafe_allow_html=True)
        groupes = db.get_groupes_tontine()
        if groupes and membre_actif:
            with st.form("form_cotisation"):
                options_groupes = {g['nom_groupe']: g['id'] for g in groupes}
                groupe_choisi = st.selectbox("Groupe de tontine", list(options_groupes.keys()))
                groupe_id = options_groupes[groupe_choisi]
                groupe_info = next(g for g in groupes if g['id'] == groupe_id)

                col1, col2 = st.columns(2)
                with col1:
                    montant_cot = st.number_input("Montant (FCFA)", value=float(groupe_info['montant_cotisation']), step=500.0)
                    cycle = st.number_input("Numéro de cycle", min_value=1, value=1)
                with col2:
                    ref_mm = st.text_input("Référence Mobile Money")
                    commission_preview = montant_cot * (groupe_info['commission_pct'] / 100)
                    st.info(f"💡 Commission prélevée : **{ut.format_fcfa(commission_preview)}** ({groupe_info['commission_pct']}%)")

                submitted = st.form_submit_button("✅ Enregistrer la Cotisation", use_container_width=True)
                if submitted:
                    succes, msg = db.enregistrer_cotisation(groupe_id, membre_actif_id, montant_cot, ref_mm, cycle)
                    if succes:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
        else:
            st.info("Créez d'abord un groupe de tontine et sélectionnez un membre.")

    # --- Rapport PDF ---
    with tab_rapport:
        st.markdown('<div class="section-title">📄 Générer Rapport PDF</div>', unsafe_allow_html=True)
        groupes = db.get_groupes_tontine()
        if groupes:
            options_groupes = {g['nom_groupe']: g for g in groupes}
            groupe_choisi_nom = st.selectbox("Choisir le groupe", list(options_groupes.keys()), key="pdf_groupe")
            groupe_choisi = options_groupes[groupe_choisi_nom]

            if st.button("📄 Générer le PDF", use_container_width=True):
                membres_groupe = db.get_membres_groupe(groupe_choisi['id'])
                cotisations = db.get_cotisations_groupe(groupe_choisi['id'])
                pdf_bytes = ut.generer_pdf_tontine(
                    groupe_choisi_nom, membres_groupe, cotisations, groupe_choisi
                )
                st.download_button(
                    "⬇️ Télécharger le Rapport PDF",
                    pdf_bytes,
                    f"tontine_{groupe_choisi_nom.replace(' ', '_')}.pdf",
                    "application/pdf",
                    use_container_width=True
                )
        else:
            st.info("Aucun groupe disponible.")


# =============================================================================
# PAGE : CRÉDIT AGRICOLE & ÉLEVAGE
# =============================================================================

elif page == "💳 Crédit Agricole & Élevage":
    st.markdown(ut.header_sahel_html("Crédit Agricole & Élevage", "Financez vos activités avec un crédit adapté"), unsafe_allow_html=True)

    if not membre_actif:
        st.warning("⚠️ Sélectionnez un membre dans la barre latérale.")
        st.stop()

    # Plafond crédit basé sur l'épargne
    plafond = membre_actif['epargne_totale'] * 2

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(ut.carte_metrique_html("🌾", "Épargne actuelle", ut.format_fcfa(membre_actif['epargne_totale'])), unsafe_allow_html=True)
    with col2:
        st.markdown(ut.carte_metrique_html("💳", "Plafond crédit (2x épargne)", ut.format_fcfa(plafond), "vert"), unsafe_allow_html=True)
    with col3:
        credits_actifs = [c for c in db.get_credits_membre(membre_actif_id) if c['statut'] in ('accorde', 'en_retard')]
        st.markdown(ut.carte_metrique_html("📋", "Crédits actifs", str(len(credits_actifs)), "sable"), unsafe_allow_html=True)

    tab_demande, tab_validation, tab_remboursement, tab_historique = st.tabs([
        "📝 Demander Crédit", "✅ Validation Admin", "💸 Rembourser", "📋 Historique"
    ])

    # --- Demande de crédit ---
    with tab_demande:
        st.markdown('<div class="section-title">📝 Nouvelle Demande de Crédit</div>', unsafe_allow_html=True)

        if plafond <= 0:
            st.error("❌ Vous devez d'abord épargner pour obtenir un crédit. Votre plafond actuel est 0 FCFA.")
        else:
            type_credit = st.radio("Type de crédit", ["agricole", "elevage"], format_func=lambda x: "🌾 Agricole" if x == "agricole" else "🐄 Élevage", horizontal=True)

            with st.form("form_credit"):
                col1, col2 = st.columns(2)
                with col1:
                    montant = st.number_input(
                        f"Montant demandé (max {ut.format_fcfa(plafond)})",
                        min_value=5000.0,
                        max_value=float(plafond),
                        step=5000.0,
                        value=min(50000.0, float(plafond))
                    )
                    if type_credit == "elevage":
                        sous_type = st.selectbox("Type d'élevage", ["Bovin", "Ovin", "Caprin", "Volaille"])
                    else:
                        sous_type = None

                with col2:
                    if type_credit == "agricole":
                        duree = st.slider("Durée (mois)", min_value=6, max_value=12, value=9)
                        st.info("ℹ️ **Crédit Agricole** : Premier remboursement après 3 mois de différé.")
                    else:
                        duree = st.slider("Durée du cycle (mois)", min_value=3, max_value=8, value=6)
                        st.info(f"ℹ️ **Crédit Élevage** : Remboursement en fin de cycle ({duree} mois).")

                submitted = st.form_submit_button("📝 Soumettre la Demande", use_container_width=True)
                if submitted:
                    succes, msg = db.demander_credit(membre_actif_id, type_credit, montant, duree, sous_type)
                    if succes:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    # --- Validation Admin ---
    with tab_validation:
        st.markdown('<div class="section-title">✅ Validation des Demandes de Crédit</div>', unsafe_allow_html=True)

        if not st.session_state.admin_connecte:
            st.error("🔐 Accès réservé à l'administrateur. Connectez-vous dans la barre latérale.")
        else:
            credits_attente = db.get_credits_en_attente()
            if credits_attente:
                for credit in credits_attente:
                    plafond_membre = credit['epargne_totale'] * 2
                    with st.expander(f"📋 {credit['nom_membre']} — {ut.format_fcfa(credit['montant_demande'])} ({credit['type_credit'].upper()})"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Membre :** {credit['nom_membre']}")
                            st.write(f"**Téléphone :** {credit['telephone']}")
                            st.write(f"**Type :** {credit['type_credit'].upper()}")
                            if credit.get('sous_type'):
                                st.write(f"**Sous-type :** {credit['sous_type']}")
                        with col2:
                            st.write(f"**Montant demandé :** {ut.format_fcfa(credit['montant_demande'])}")
                            st.write(f"**Épargne membre :** {ut.format_fcfa(credit['epargne_totale'])}")
                            st.write(f"**Plafond autorisé :** {ut.format_fcfa(plafond_membre)}")
                            st.write(f"**Durée :** {credit['duree_mois']} mois")

                        with st.form(f"form_valid_{credit['id']}"):
                            col1, col2 = st.columns(2)
                            with col1:
                                montant_accorde = st.number_input(
                                    "Montant accordé (FCFA)",
                                    value=float(credit['montant_demande']),
                                    max_value=float(plafond_membre),
                                    step=1000.0,
                                    key=f"montant_{credit['id']}"
                                )
                            with col2:
                                commentaire_admin = st.text_input("Commentaire admin", key=f"comm_{credit['id']}")

                            col1, col2 = st.columns(2)
                            with col1:
                                if st.form_submit_button("✅ Valider & Décaisser", use_container_width=True):
                                    succes, msg = db.valider_credit(credit['id'], montant_accorde, commentaire_admin)
                                    if succes:
                                        st.success(msg)
                                        st.rerun()
                                    else:
                                        st.error(msg)
            else:
                st.info("✅ Aucune demande de crédit en attente.")

    # --- Remboursement ---
    with tab_remboursement:
        st.markdown('<div class="section-title">💸 Remboursement d\'Échéance</div>', unsafe_allow_html=True)

        credits_actifs = db.get_credits_membre(membre_actif_id)
        credits_actifs = [c for c in credits_actifs if c['statut'] in ('accorde', 'en_retard')]

        if credits_actifs:
            for credit in credits_actifs:
                st.markdown(f"**Crédit {credit['type_credit'].upper()} — {ut.format_fcfa(credit['montant_accorde'])} | Restant: {ut.format_fcfa(credit['solde_restant'])}**")
                echeancier = db.get_echeancier_credit(credit['id'])

                if echeancier:
                    df_ech = pd.DataFrame(echeancier)
                    df_ech['Retard'] = df_ech['date_echeance'].apply(
                        lambda d: f"⚠️ {ut.calculer_jours_retard(d)}j" if ut.calculer_jours_retard(d) > 0 and df_ech.loc[df_ech['date_echeance'] == d, 'statut'].values[0] != 'paye' else ""
                    )
                    df_ech['date_echeance'] = df_ech['date_echeance'].apply(ut.format_date)
                    df_ech['montant_prevu'] = df_ech['montant_prevu'].apply(lambda x: f"{x:,.0f}".replace(",", " "))
                    df_ech['montant_paye'] = df_ech['montant_paye'].apply(lambda x: f"{x:,.0f}".replace(",", " "))
                    df_ech['statut'] = df_ech['statut'].apply(ut.statut_badge)
                    df_affichage = df_ech[['date_echeance', 'montant_prevu', 'montant_paye', 'statut', 'Retard']].copy()
                    df_affichage.columns = ['Échéance', 'Prévu (FCFA)', 'Payé (FCFA)', 'Statut', 'Retard']
                    st.dataframe(df_affichage, use_container_width=True, hide_index=True)

                    # Formulaire paiement
                    echeances_dues = [e for e in echeancier if e['statut'] in ('en_attente', 'retard')]
                    if echeances_dues:
                        echeance_prochaine = echeances_dues[0]
                        with st.form(f"form_remb_{credit['id']}"):
                            col1, col2 = st.columns(2)
                            with col1:
                                montant_paiement = st.number_input(
                                    f"Montant à payer (prévu: {ut.format_fcfa(echeance_prochaine['montant_prevu'])})",
                                    min_value=0.0,
                                    value=float(echeance_prochaine['montant_prevu']),
                                    step=500.0,
                                    key=f"mpaiement_{credit['id']}"
                                )
                            with col2:
                                ref_remb = st.text_input("Référence Mobile Money", key=f"ref_remb_{credit['id']}")

                            if st.form_submit_button("💸 Payer cette Échéance", use_container_width=True):
                                succes, msg = db.payer_echeance(echeance_prochaine['id'], montant_paiement, ref_remb)
                                if succes:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                st.divider()
        else:
            st.info("Aucun crédit actif pour ce membre.")

    # --- Historique crédits ---
    with tab_historique:
        st.markdown('<div class="section-title">📋 Historique des Crédits</div>', unsafe_allow_html=True)
        tous_credits = db.get_credits_membre(membre_actif_id)
        if tous_credits:
            df = pd.DataFrame(tous_credits)
            df['statut'] = df['statut'].apply(ut.statut_badge)
            df['montant_demande'] = df['montant_demande'].apply(lambda x: f"{x:,.0f}".replace(",", " "))
            df['date_demande'] = df['date_demande'].apply(ut.format_date)
            cols = ['date_demande', 'type_credit', 'sous_type', 'montant_demande', 'duree_mois', 'statut']
            df_aff = df[[c for c in cols if c in df.columns]].copy()
            df_aff.columns = ['Date Demande', 'Type', 'Sous-type', 'Montant (FCFA)', 'Durée (mois)', 'Statut']
            st.dataframe(df_aff, use_container_width=True, hide_index=True)
        else:
            st.info("Aucun crédit pour ce membre.")


# =============================================================================
# PAGE : PAIEMENT MARCHÉ
# =============================================================================

elif page == "🛒 Paiement Marché":
    st.markdown(ut.header_sahel_html("Paiement Marché", "Virements entre membres et paiements fournisseurs"), unsafe_allow_html=True)

    if not membre_actif:
        st.warning("⚠️ Sélectionnez un membre dans la barre latérale.")
        st.stop()

    st.markdown(ut.carte_metrique_html("💰", f"Solde disponible — {membre_actif['prenom']} {membre_actif['nom']}", ut.format_fcfa(membre_actif['solde_total'])), unsafe_allow_html=True)

    tab_virement, tab_fournisseur, tab_historique = st.tabs([
        "🔄 Virement Membre", "🏪 Paiement Fournisseur", "📋 Historique"
    ])

    # --- Virement ---
    with tab_virement:
        st.markdown('<div class="section-title">🔄 Virement vers un Membre</div>', unsafe_allow_html=True)
        membres_tous = db.get_tous_membres()
        autres_membres = [m for m in membres_tous if m['id'] != membre_actif_id]

        if autres_membres:
            with st.form("form_virement"):
                options_dest = {f"{m['prenom']} {m['nom']} ({m['telephone']})": m['id'] for m in autres_membres}
                destinataire_nom = st.selectbox("Destinataire *", list(options_dest.keys()))
                destinataire_id = options_dest[destinataire_nom]

                col1, col2 = st.columns(2)
                with col1:
                    montant_virement = st.number_input(
                        "Montant (FCFA)",
                        min_value=100.0,
                        max_value=float(membre_actif['solde_total']),
                        step=500.0,
                        value=1000.0
                    )
                with col2:
                    motif = st.text_input("Motif", placeholder="ex: Achat semences, Remboursement dette")
                    ref_mm = st.text_input("Référence Mobile Money")

                submitted = st.form_submit_button("🔄 Effectuer le Virement", use_container_width=True)
                if submitted:
                    succes, msg = db.effectuer_virement(membre_actif_id, destinataire_id, montant_virement, motif, ref_mm)
                    if succes:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
        else:
            st.info("Aucun autre membre disponible pour un virement.")

    # --- Paiement Fournisseur ---
    with tab_fournisseur:
        st.markdown('<div class="section-title">🏪 Paiement Fournisseur / Achat Groupé</div>', unsafe_allow_html=True)
        with st.form("form_fournisseur"):
            nom_fournisseur = st.text_input("Nom du fournisseur *", placeholder="ex: SODECOTON, Coopérative Intrants Maroua")
            col1, col2 = st.columns(2)
            with col1:
                montant_four = st.number_input(
                    "Montant (FCFA)",
                    min_value=100.0,
                    max_value=float(membre_actif['solde_total']),
                    step=500.0
                )
                motif_four = st.text_input("Nature de l'achat", placeholder="ex: Engrais NPK, Aliment bétail, Pesticides")
            with col2:
                ref_four = st.text_input("Référence bon de commande / Mobile Money")

            submitted = st.form_submit_button("🏪 Confirmer le Paiement", use_container_width=True)
            if submitted and nom_fournisseur:
                succes, msg = db.payer_fournisseur(membre_actif_id, nom_fournisseur, montant_four, motif_four, ref_four)
                if succes:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # --- Historique ---
    with tab_historique:
        st.markdown('<div class="section-title">📋 Historique des Transactions</div>', unsafe_allow_html=True)
        transactions = db.get_historique_marche(membre_actif_id)
        if transactions:
            df = pd.DataFrame(transactions)
            df['date_transaction'] = df['date_transaction'].apply(ut.format_date)
            df['montant'] = df['montant'].apply(lambda x: f"{x:,.0f} FCFA".replace(",", " "))
            cols_affichage = ['date_transaction', 'type_transaction', 'montant',
                              'nom_expediteur', 'nom_destinataire', 'nom_fournisseur', 'motif']
            df_aff = df[[c for c in cols_affichage if c in df.columns]].copy()
            df_aff.columns = ['Date', 'Type', 'Montant', 'Expéditeur', 'Destinataire', 'Fournisseur', 'Motif']
            st.dataframe(df_aff, use_container_width=True, hide_index=True)
        else:
            st.info("Aucune transaction marché pour ce membre.")


# =============================================================================
# PAGE : SIMULATEUR D'ACCÈS (USSD + WhatsApp)
# =============================================================================

elif page == "📡 Simulateur d'Accès":
    st.markdown(ut.header_sahel_html("Simulateur d'Accès Multi-Canal", "Accès USSD (*123#) et WhatsApp sans internet haut débit"), unsafe_allow_html=True)

    tab_ussd, tab_whatsapp = st.tabs(["📟 Simulateur USSD (*123#)", "💬 Simulateur WhatsApp"])

    # ===== SIMULATEUR USSD =====
    with tab_ussd:
        col_phone, col_info = st.columns([1, 1])

        with col_phone:
            st.markdown("### 📟 *123# — SAHEL PAY")
            # Affichage de l'écran USSD
            affichage = st.session_state.ussd_etat.get('affichage', '')
            st.markdown(f'<div class="ussd-screen">{affichage}</div>', unsafe_allow_html=True)

            # Sélection du membre pour le USSD
            membres = db.get_tous_membres()
            if membres:
                options_membres_ussd = {f"{m['prenom']} {m['nom']}": m['id'] for m in membres}
                membre_ussd_nom = st.selectbox("Compte USSD (simulé)", list(options_membres_ussd.keys()), key="ussd_membre")
                membre_ussd_id = options_membres_ussd[membre_ussd_nom]
            else:
                membre_ussd_id = None

            # Pavé numérique USSD
            st.markdown("**Tapez votre choix :**")
            cols = st.columns(4)
            touches = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#']
            for i, touche in enumerate(touches):
                with cols[i % 4]:
                    if st.button(touche, key=f"ussd_{touche}", use_container_width=True):
                        st.session_state.ussd_etat = ut.SimulateurUSSD.traiter_input(
                            st.session_state.ussd_etat, touche, membre_ussd_id
                        )
                        st.rerun()

            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Recommencer", use_container_width=True):
                    st.session_state.ussd_etat = ut.SimulateurUSSD.get_etat_initial()
                    st.rerun()

        with col_info:
            st.markdown("### ℹ️ Guide d'utilisation USSD")
            st.info("""
**Comment ça marche :**

1. Composez **\\*123#** sur votre téléphone
2. Un menu textuel apparaît sur votre écran
3. Tapez le chiffre correspondant à votre choix
4. Naviguez dans les sous-menus
5. Tapez **0** pour revenir au menu précédent

**Actions disponibles :**
- 📊 Consulter votre solde
- 💵 Déposer 500 / 1 000 / 2 000 FCFA
- 💳 Voir vos crédits actifs
- 💸 Effectuer des paiements

**Avantage USSD :**
Fonctionne sur **tout téléphone mobile** (y compris les téléphones basiques), même sans connexion internet. Parfait pour les zones rurales de l'Extrême-Nord.
            """)

            # Historique des touches pressées
            historique = st.session_state.ussd_etat.get('historique', [])
            if historique:
                st.markdown(f"**Historique session :** `{'→'.join(historique[-10:])}`")

    # ===== SIMULATEUR WHATSAPP =====
    with tab_whatsapp:
        col_chat, col_commandes = st.columns([3, 2])

        with col_chat:
            st.markdown("### 💬 SAHEL PAY sur WhatsApp")

            # En-tête WhatsApp
            st.markdown("""
            <div class="whatsapp-container">
                <div class="whatsapp-header">
                    🌾 SAHEL PAY Bot | En ligne
                </div>
            """, unsafe_allow_html=True)

            # Affichage de l'historique des messages
            if st.session_state.wa_historique:
                for msg in st.session_state.wa_historique:
                    if msg['type'] == 'user':
                        st.markdown(f'<div class="msg-user">📱 {msg["texte"]}</div>', unsafe_allow_html=True)
                    else:
                        # Formatter les messages bold (*texte*)
                        texte_formate = msg['texte'].replace('\n', '<br>')
                        import re
                        texte_formate = re.sub(r'\*(.+?)\*', r'<b>\1</b>', texte_formate)
                        st.markdown(f'<div class="msg-bot">🌾 {texte_formate}</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="msg-bot">🌾 Bonjour ! Je suis le bot SAHEL PAY.<br>Tapez <b>Aide</b> pour voir les commandes disponibles.</div>', unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)

            # Sélection membre WhatsApp
            membres = db.get_tous_membres()
            if membres:
                options_membres_wa = {f"{m['prenom']} {m['nom']}": m['id'] for m in membres}
                membre_wa_nom = st.selectbox("Compte WhatsApp (simulé)", list(options_membres_wa.keys()), key="wa_membre")
                st.session_state.wa_membre_id = options_membres_wa[membre_wa_nom]

        with col_commandes:
            st.markdown("### ⚡ Commandes Rapides")
            st.markdown("Cliquez sur un bouton pour simuler un message WhatsApp :")

            # Boutons de commandes prédéfinies
            commandes_rapides = [
                ("📊 Mon solde", "Mon solde"),
                ("💵 Déposer 500 FCFA", "Déposer 500"),
                ("💵 Déposer 1 000 FCFA", "Déposer 1000"),
                ("💵 Déposer 2 000 FCFA", "Déposer 2000"),
                ("💳 Mes crédits", "Mes crédits"),
                ("💸 Rembourser 5 000 FCFA", "Rembourser 5000 FCFA"),
                ("❓ Aide", "Aide"),
            ]

            for label, commande in commandes_rapides:
                if st.button(label, key=f"wa_{commande}", use_container_width=True):
                    # Ajouter le message utilisateur
                    st.session_state.wa_historique.append({'type': 'user', 'texte': commande})

                    # Traiter la commande et obtenir la réponse
                    reponse, action_faite = ut.traiter_message_whatsapp(
                        commande,
                        st.session_state.wa_membre_id
                    )

                    # Ajouter la réponse du bot
                    st.session_state.wa_historique.append({'type': 'bot', 'texte': reponse})

                    # Garder maximum 20 messages
                    if len(st.session_state.wa_historique) > 20:
                        st.session_state.wa_historique = st.session_state.wa_historique[-20:]

                    st.rerun()

            st.divider()

            # Saisie libre
            with st.form("form_wa_libre"):
                message_libre = st.text_input("Ou tapez votre message", placeholder="ex: Mon solde")
                if st.form_submit_button("📤 Envoyer", use_container_width=True) and message_libre:
                    st.session_state.wa_historique.append({'type': 'user', 'texte': message_libre})
                    reponse, _ = ut.traiter_message_whatsapp(message_libre, st.session_state.wa_membre_id)
                    st.session_state.wa_historique.append({'type': 'bot', 'texte': reponse})
                    st.rerun()

            if st.button("🗑️ Effacer la conversation", use_container_width=True):
                st.session_state.wa_historique = []
                st.rerun()


# =============================================================================
# PAGE : DASHBOARD ADMIN
# =============================================================================

elif page == "📊 Dashboard Admin":
    st.markdown(ut.header_sahel_html("Dashboard Administrateur", "Santé financière de la plateforme"), unsafe_allow_html=True)

    if not st.session_state.admin_connecte:
        st.error("🔐 Accès réservé à l'administrateur. Connectez-vous dans la barre latérale avec le mot de passe admin.")
        st.stop()

    # Actualiser les stats
    stats = db.get_stats_globales()

    # --- KPIs principaux ---
    st.markdown('<div class="section-title">📊 Indicateurs Clés de Performance</div>', unsafe_allow_html=True)
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.markdown(ut.carte_metrique_html("💰", "Épargne Totale", ut.format_fcfa(stats['total_epargne'])), unsafe_allow_html=True)
    with col2:
        st.markdown(ut.carte_metrique_html("💳", "Prêts Actifs", ut.format_fcfa(stats['total_prets_actifs']), "vert"), unsafe_allow_html=True)
    with col3:
        st.markdown(ut.carte_metrique_html("👥", "Membres", str(stats['nb_membres']), "sable"), unsafe_allow_html=True)
    with col4:
        couleur_taux = "vert" if stats['taux_remboursement'] >= 80 else "terracotta"
        st.markdown(ut.carte_metrique_html("📈", "Taux Remboursement", f"{stats['taux_remboursement']:.1f}%", couleur_taux), unsafe_allow_html=True)
    with col5:
        st.markdown(ut.carte_metrique_html("🏦", "Commissions Tontine", ut.format_fcfa(stats['commissions_tontine']), "vert"), unsafe_allow_html=True)

    st.divider()

    # --- Graphiques ---
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        st.markdown('<div class="section-title">📈 Évolution des Dépôts</div>', unsafe_allow_html=True)
        if stats['depots_mensuels']:
            df_dep = pd.DataFrame(stats['depots_mensuels'])
            df_dep = df_dep.sort_values('mois')
            fig = px.area(
                df_dep, x='mois', y='total',
                title="Dépôts d'épargne par mois (FCFA)",
                color_discrete_sequence=['#C1440E'],
                labels={'mois': 'Mois', 'total': 'FCFA'}
            )
            fig.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                title_font_color='#C1440E'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Aucun dépôt enregistré pour l'instant.")

    with col_g2:
        st.markdown('<div class="section-title">👥 Répartition des Membres</div>', unsafe_allow_html=True)
        if stats['repartition_membres']:
            df_rep = pd.DataFrame(stats['repartition_membres'])
            fig_pie = px.pie(
                df_rep, values='nb', names='type_membre',
                title="Types de membres",
                color_discrete_sequence=['#C1440E', '#5C7A3E', '#F5DEB3', '#E8673A'],
                hole=0.4
            )
            fig_pie.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                title_font_color='#C1440E'
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("Aucun membre inscrit.")

    # --- Alertes retards ---
    st.divider()
    st.markdown('<div class="section-title">⚠️ Alertes Remboursements</div>', unsafe_allow_html=True)
    echeances = db.get_tous_remboursements_echeance()
    echeances_retard = [e for e in echeances if ut.calculer_jours_retard(e['date_echeance']) > 0]

    if echeances_retard:
        for e in echeances_retard[:10]:
            jours = ut.calculer_jours_retard(e['date_echeance'])
            st.markdown(f"""
            <div class="alerte-retard">
                ⚠️ <b>{e['nom_membre']}</b> ({e['telephone']}) —
                {ut.format_fcfa(e['montant_prevu'])} due le {ut.format_date(e['date_echeance'])} —
                <b>{jours} jour(s) de retard</b> | Crédit : {e['type_credit'].upper()}
            </div>
            """, unsafe_allow_html=True)
    else:
        st.success("✅ Aucun remboursement en retard.")

    # --- Crédits actifs ---
    st.divider()
    st.markdown('<div class="section-title">💳 Portefeuille Crédits Actifs</div>', unsafe_allow_html=True)
    credits_actifs = db.get_tous_credits_actifs()
    if credits_actifs:
        df_credits = pd.DataFrame(credits_actifs)
        df_credits_aff = df_credits[['nom_membre', 'type_credit', 'montant_accorde', 'solde_restant', 'duree_mois', 'statut']].copy()
        df_credits_aff['montant_accorde'] = df_credits_aff['montant_accorde'].apply(lambda x: f"{x:,.0f}".replace(",", " "))
        df_credits_aff['solde_restant'] = df_credits_aff['solde_restant'].apply(lambda x: f"{x:,.0f}".replace(",", " "))
        df_credits_aff['statut'] = df_credits_aff['statut'].apply(ut.statut_badge)
        df_credits_aff.columns = ['Membre', 'Type', 'Accordé (FCFA)', 'Restant (FCFA)', 'Durée (mois)', 'Statut']
        st.dataframe(df_credits_aff, use_container_width=True, hide_index=True)

        # Jauge taux de remboursement
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=stats['taux_remboursement'],
            title={'text': "Taux de Remboursement (%)"},
            gauge={
                'axis': {'range': [0, 100]},
                'bar': {'color': "#5C7A3E"},
                'steps': [
                    {'range': [0, 60], 'color': "#FFE0D0"},
                    {'range': [60, 80], 'color': "#FFF3D0"},
                    {'range': [80, 100], 'color': "#D0F0D0"}
                ],
                'threshold': {'line': {'color': "#C1440E", 'width': 4}, 'thickness': 0.75, 'value': 80}
            }
        ))
        fig_gauge.update_layout(paper_bgcolor='rgba(0,0,0,0)', height=250)
        st.plotly_chart(fig_gauge, use_container_width=True)

    # --- Export Rapport ---
    st.divider()
    st.markdown('<div class="section-title">📥 Exporter Rapport</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)

    with col1:
        if st.button("📊 Générer Rapport Excel", use_container_width=True):
            membres_all = db.get_tous_membres()
            credits_all = db.get_tous_credits_actifs()
            excel_bytes = ut.exporter_rapport_excel(stats, membres_all, credits_all, [])
            st.download_button(
                "⬇️ Télécharger le Rapport Excel",
                excel_bytes,
                f"rapport_sahel_pay_{datetime.now().strftime('%Y%m%d')}.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
    with col2:
        membres_all = db.get_tous_membres()
        csv_bytes = ut.exporter_csv_membres(membres_all)
        st.download_button(
            "📋 Exporter Membres CSV",
            csv_bytes,
            f"membres_{datetime.now().strftime('%Y%m%d')}.csv",
            "text/csv",
            use_container_width=True
        )

    # --- Paramètres système ---
    st.divider()
    with st.expander("⚙️ Paramètres Système"):
        col1, col2 = st.columns(2)
        with col1:
            saison = db.get_parametre('saison_retrait_active') == 'true'
            if st.toggle("🌾 Saison de retrait active", value=saison):
                db.set_parametre('saison_retrait_active', 'true')
            else:
                db.set_parametre('saison_retrait_active', 'false')
        with col2:
            taux_agri = float(db.get_parametre('taux_interet_agricole') or 5.0)
            nouveau_taux = st.number_input("Taux intérêt agricole (%)", value=taux_agri, step=0.5, min_value=0.0)
            if st.button("Mettre à jour le taux"):
                db.set_parametre('taux_interet_agricole', str(nouveau_taux))
                st.success("Taux mis à jour !")
