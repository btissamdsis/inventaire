import streamlit as st
import sqlite3
import pandas as pd
import io
import os

# ==================== CONFIGURATION ====================
st.set_page_config(page_title="Inventaire Mobilier", page_icon="📦", layout="wide")

DB_NAME = 'inventaire.db'

# ==================== UTILITAIRES BDD ====================

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    if not os.path.exists(DB_NAME):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.executescript('''
            CREATE TABLE IF NOT EXISTS bureaux (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL UNIQUE
            );

            -- CORRECTION ICI : "nom TEXT NOT NULL" (j'ai retiré le mot UNIQUE)
            CREATE TABLE IF NOT EXISTS mobiliers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                quantite_demandee INTEGER DEFAULT 0,
                quantite_livree INTEGER DEFAULT 0,
                observation TEXT
            );

            CREATE TABLE IF NOT EXISTS descriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mobilier_id INTEGER,
                texte_description TEXT NOT NULL,
                est_conforme TEXT DEFAULT 'Non vérifié',
                FOREIGN KEY (mobilier_id) REFERENCES mobiliers(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS affectations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bureau_id INTEGER,
                mobilier_id INTEGER,
                quantite INTEGER DEFAULT 1,
                observation TEXT,
                FOREIGN KEY (bureau_id) REFERENCES bureaux(id) ON DELETE CASCADE,
                FOREIGN KEY (mobilier_id) REFERENCES mobiliers(id) ON DELETE CASCADE
            );
        ''')
        conn.commit()
        conn.close()

# ---> C'EST CETTE FONCTION QUI MANQUAIT <---
def run_query(query, params=(), fetch=False):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)
        if fetch:
            return [dict(row) for row in cursor.fetchall()]
        conn.commit()
    except sqlite3.Error as err:
        st.error(f"Erreur SQL: {err}")
    finally:
        conn.close()

# Initialisation de la base au démarrage
init_db()
def init_db():
    # Crée le fichier et les tables si elles n'existent pas
    if not os.path.exists(DB_NAME):
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.executescript('''
            CREATE TABLE IF NOT EXISTS bureaux (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL UNIQUE
            );

            -- Table mobiliers enrichie
            CREATE TABLE IF NOT EXISTS mobiliers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL UNIQUE,
                quantite_demandee INTEGER DEFAULT 0,
                quantite_livree INTEGER DEFAULT 0,
                observation TEXT
            );

            -- NOUVELLE TABLE : descriptions (liée au mobilier)
            CREATE TABLE IF NOT EXISTS descriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mobilier_id INTEGER,
                texte_description TEXT NOT NULL,
                est_conforme TEXT DEFAULT 'Non vérifié',
                FOREIGN KEY (mobilier_id) REFERENCES mobiliers(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS affectations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bureau_id INTEGER,
                mobilier_id INTEGER,
                quantite INTEGER DEFAULT 1,
                observation TEXT,
                FOREIGN KEY (bureau_id) REFERENCES bureaux(id) ON DELETE CASCADE,
                FOREIGN KEY (mobilier_id) REFERENCES mobiliers(id) ON DELETE CASCADE
            );
        ''')
        conn.commit()
        conn.close()
# ==================== INTERFACE UTILISATEUR ====================
st.title("📦 Gestion d'Inventaire des Bureaux")

# Déclaration de tous vos onglets
tab_accueil, tab_bureaux, tab_catalogue, tab_affectation, tab_livraison, tab_export = st.tabs([
    "🏠 Accueil", 
    "🏢 Bureaux", 
    "📦 Catalogue", 
    "🪑 Affectations", 
    "✅ Contrôle & Livraison", 
    "📊 Exports"
])
# ----------------- ONGLET 1 : BUREAUX -----------------
with tab_bureaux:
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Nouveau Bureau")
        with st.form("form_bureau", clear_on_submit=True):
            nom_bureau = st.text_input("Nom ou N° du bureau")
            if st.form_submit_button("Créer") and nom_bureau:
                run_query("INSERT OR IGNORE INTO bureaux (nom) VALUES (?)", (nom_bureau.strip(),))
                st.success("Bureau ajouté !")
                st.rerun()

    with col2:
        st.subheader("Liste des Bureaux")
        
        # --- Affichage du message de succès après rechargement ---
        if "msg_success_bureau" in st.session_state:
            st.success(st.session_state["msg_success_bureau"])
            # On supprime le message pour qu'il ne s'affiche qu'une fois
            del st.session_state["msg_success_bureau"]

        bureaux = run_query("SELECT * FROM bureaux ORDER BY nom", fetch=True)
        
        if bureaux:
            df_bureaux = pd.DataFrame(bureaux)
            st.dataframe(df_bureaux, use_container_width=True, hide_index=True)
            
            # --- SECTION MODIFICATION ---
            st.markdown("---")
            st.subheader("📝 Renommer un bureau")
            
            # 👇 AJOUT DE clear_on_submit=True ICI 👇
            with st.form("edit_bureau_form", clear_on_submit=True):
                bureau_a_renommer = st.selectbox("Bureau à modifier", df_bureaux['nom'], key="select_rename_bureau")
                nouveau_nom = st.text_input("Nouveau nom", key="input_rename_bureau")
                
                submit_edit = st.form_submit_button("Mettre à jour le nom")
                
                if submit_edit:
                    if nouveau_nom:
                        # 1. Mise à jour SQL
                        run_query("UPDATE bureaux SET nom = ? WHERE nom = ?", (nouveau_nom.strip(), bureau_a_renommer))
                        
                        # 2. STOCKAGE DU MESSAGE pour le prochain affichage
                        st.session_state["msg_success_bureau"] = f"✅ Bureau modifié : '{bureau_a_renommer}' ➔ '{nouveau_nom}'."
                        
                        # 3. RECHARGEMENT de la page
                        # (Le formulaire se videra tout seul grâce à clear_on_submit=True)
                        st.rerun()
                    else:
                        st.error("Veuillez saisir un nom avant de valider.")
            
            # --- SECTION SUPPRESSION ---
            st.markdown("---")
            bureau_to_delete = st.selectbox("Sélectionnez un bureau à supprimer", df_bureaux['nom'], key="select_delete_bureau")
            
            if st.button("Supprimer ce bureau", key="btn_delete_bureau"):
                run_query("DELETE FROM bureaux WHERE nom = ?", (bureau_to_delete,))
                st.session_state["msg_success_bureau"] = "✅ Bureau supprimé avec succès."
                st.rerun()


# ----------------- ONGLET 2 : CATALOGUE -----------------
with tab_catalogue:
    import re 

    st.subheader("📥 Importation de nouveaux mobiliers")
    uploaded_file = st.file_uploader("Choisissez votre fichier Excel (.xlsx)", type=["xlsx", "xls"], key="uploader_catalogue")
    
    if uploaded_file is not None:
        try:
            df_raw = pd.read_excel(uploaded_file, header=0)
            col_id = df_raw.columns[0]
            col_nom = df_raw.columns[1]
            col_desc = df_raw.columns[2]
            col_qte_dem = df_raw.columns[4]

            df_clean = df_raw.copy()
            df_clean[col_id] = df_clean[col_id].ffill() 
            df_clean[col_nom] = df_clean[col_nom].ffill()
            df_clean[col_qte_dem] = df_clean[col_qte_dem].ffill()

            # --- TRAITEMENT DU TABLEAU 1 (Articles) ---
            df_articles_prev = df_clean.groupby([col_id, col_nom, col_qte_dem]).size().reset_index().iloc[:, :3]
            df_articles_prev.columns = ['ID', 'Nom_Original', 'Quantite_Demandee']
            # Nettoyage du nom
            df_articles_prev['Nom_Nettoye'] = df_articles_prev['Nom_Original'].apply(lambda x: re.sub(r'^\d+\)\s*', '', str(x)).strip())

            # --- TRAITEMENT DU TABLEAU 2 (Descriptions) ---
            df_desc_prev = df_clean[[col_id, col_nom, col_desc]].dropna(subset=[col_desc])
            df_desc_prev.columns = ['ID', 'Nom_Original', 'Description']
            # APPLIQUER LE MÊME TRAITEMENT ICI AUSSI pour l'aperçu
            df_desc_prev['Nom_Nettoye'] = df_desc_prev['Nom_Original'].apply(lambda x: re.sub(r'^\d+\)\s*', '', str(x)).strip())

            # --- APERÇU ---
            with st.expander("🔍 Voir l'aperçu avant importation (Noms nettoyés)", expanded=True):
                st.write("**Tableau 1 : Articles**")
                # On affiche la colonne nettoyée
                st.dataframe(df_articles_prev[['ID', 'Nom_Nettoye', 'Quantite_Demandee']], use_container_width=True, hide_index=True)
                
                st.write("**Tableau 2 : Descriptions**")
                # On affiche l'ID, le Nom nettoyé et la Description
                st.dataframe(df_desc_prev[['ID', 'Nom_Nettoye', 'Description']], use_container_width=True, hide_index=True)

                if st.button("🚀 Confirmer l'importation", type="primary", use_container_width=True):
                    nb_art = 0
                    nb_desc = 0 # CORRECTION ICI : au lieu de nb_d
                    
                    for _, row in df_articles_prev.iterrows():
                        id_art = int(row['ID'])
                        nom_final = row['Nom_Nettoye']
                        qte_d = int(row['Quantite_Demandee']) if pd.notna(row['Quantite_Demandee']) else 0
                        
                        existe = run_query("SELECT id FROM mobiliers WHERE id = ?", (id_art,), fetch=True)
                        if not existe:
                            run_query("INSERT INTO mobiliers (id, nom, quantite_demandee) VALUES (?, ?, ?)", 
                                      (id_art, nom_final, qte_d))
                            nb_art += 1
                            
                            desc_liees = df_desc_prev[df_desc_prev['ID'] == row['ID']]
                            for _, d_row in desc_liees.iterrows():
                                texte_d = str(d_row['Description']).strip()
                                run_query("INSERT INTO descriptions (mobilier_id, texte_description) VALUES (?, ?)", (id_art, texte_d))
                                nb_desc += 1 # CORRECTION ICI AUSSI
                    
                    st.success(f"✅ Importation réussie : {nb_art} articles et {nb_desc} descriptions.")
                    st.rerun()

        except Exception as e:
            st.error(f"Erreur de lecture : {e}")

    st.divider()

    # --- AFFICHAGE DE LA BASE ---
    st.subheader("📋 État actuel de la Base de Données")
    
    articles_db = run_query("SELECT id as ID, nom as Nom_Article, quantite_demandee as Qté_Demandée, quantite_livree as Qté_Livrée, observation as Observation FROM mobiliers ORDER BY id", fetch=True)
    
    # Note : Ici le Nom_Article sera automatiquement propre car il provient de la table mobiliers (JOIN)
    query_desc = """
        SELECT d.mobilier_id as ID, m.nom as Nom_Article, d.texte_description as Description 
        FROM descriptions d
        JOIN mobiliers m ON d.mobilier_id = m.id
        ORDER BY d.mobilier_id
    """
    desc_db = run_query(query_desc, fetch=True)

    if articles_db:
        st.write("### 🗃️ Tableau 1 : Articles")
        st.dataframe(pd.DataFrame(articles_db), use_container_width=True, hide_index=True)
        
        st.write("### 📝 Tableau 2 : Descriptions")
        st.dataframe(pd.DataFrame(desc_db), use_container_width=True, hide_index=True)
        
        with st.expander("🗑️ Administration"):
            if st.button("Vider toute la base de données", type="secondary"):
                run_query("DELETE FROM mobiliers")
                st.rerun()
    else:
        st.info("Aucune donnée enregistrée.")
# ----------------- ONGLET 3 : AFFECTATIONS -----------------

with tab_affectation:
    st.header("Gérer l'inventaire d'un bureau")
    
    # 1. Chargement des données nécessaires
    bureaux_list = run_query("SELECT id, nom FROM bureaux ORDER BY nom", fetch=True)
    mobiliers_list = run_query("SELECT id, nom FROM mobiliers ORDER BY nom", fetch=True)
    
    if bureaux_list and mobiliers_list:
        dict_bureaux = {b['nom']: b['id'] for b in bureaux_list}
        dict_mobiliers = {m['nom']: m['id'] for m in mobiliers_list}
        
        # Sélection du bureau
        selected_bureau_name = st.selectbox("1. Choisissez un bureau", list(dict_bureaux.keys()), key="sel_bureau_main")
        selected_bureau_id = dict_bureaux[selected_bureau_name]
        
        st.markdown("---")
        col_add, col_list = st.columns([1, 2])
        
        # --- COLONNE GAUCHE : AJOUTER ---
        with col_add:
            st.subheader("➕ Ajouter du mobilier")
            
            # Recherche persistante (ne s'efface pas seule)
            recherche = st.text_input("🔍 Filtrer le catalogue...", key="search_active")
            
            liste_filtree = list(dict_mobiliers.keys())
            if recherche:
                liste_filtree = [m for m in liste_filtree if recherche.lower() in m.lower()]
            
            if liste_filtree:
                with st.form("form_ajout_mobilier", clear_on_submit=True):
                    item_to_add = st.selectbox("Choisir l'article", liste_filtree)
                    qte_to_add = st.number_input("Quantité", min_value=1, value=1)
                    obs_to_add = st.text_input("Observation")
                    
                    if st.form_submit_button("Ajouter au bureau"):
                        id_mob = dict_mobiliers[item_to_add]
                        # Vérification si déjà présent
                        exist = run_query("SELECT id, quantite FROM affectations WHERE bureau_id=? AND mobilier_id=?", 
                                         (selected_bureau_id, id_mob), fetch=True)
                        if exist:
                            run_query("UPDATE affectations SET quantite=?, observation=? WHERE id=?", 
                                     (exist[0]['quantite'] + qte_to_add, obs_to_add, exist[0]['id']))
                        else:
                            run_query("INSERT INTO affectations (bureau_id, mobilier_id, quantite, observation) VALUES (?, ?, ?, ?)", 
                                     (selected_bureau_id, id_mob, qte_to_add, obs_to_add))
                        st.success(f"Ajouté : {item_to_add}")
                        st.rerun()
            else:
                st.warning("Aucun article trouvé.")

        # --- COLONNE DROITE : LISTE & MODIFICATION ---
        with col_list:
            st.subheader(f"📋 Inventaire : {selected_bureau_name}")
            
            # Requête pour l'inventaire actuel
            query_inv = """
                SELECT a.id, m.nom as Article, a.quantite as Qte, a.observation as Obs 
                FROM affectations a 
                JOIN mobiliers m ON a.mobilier_id = m.id 
                WHERE a.bureau_id = ?
            """
            inv_data = run_query(query_inv, (selected_bureau_id,), fetch=True)
            
            if inv_data:
                df_inv = pd.DataFrame(inv_data)
                st.dataframe(df_inv[['Article', 'Qte', 'Obs']], use_container_width=True, hide_index=True)
                
                # SECTION MODIFICATION
                st.markdown("---")
                with st.expander("📝 Modifier un élément de ce bureau"):
                    # Sélection de l'article à modifier parmi ceux présents
                    art_to_edit = st.selectbox("Sélectionner l'article à modifier", df_inv['Article'].tolist(), key="sel_art_edit")
                    
                    # Récupération des valeurs actuelles
                    current_item = df_inv[df_inv['Article'] == art_to_edit].iloc[0]
                    
                    with st.form("form_edit_affectation"):
                        new_qte = st.number_input("Modifier la quantité", min_value=1, value=int(current_item['Qte']))
                        # Gestion propre de l'observation au cas où elle serait vide (None)
                        val_obs = str(current_item['Obs']) if current_item['Obs'] else ""
                        new_obs = st.text_input("Modifier l'observation", value=val_obs)
                        
                        col_btn1, col_btn2 = st.columns(2)
                        if col_btn1.form_submit_button("Sauvegarder", type="primary"):
                            run_query("UPDATE affectations SET quantite=?, observation=? WHERE id=?", 
                                     (new_qte, new_obs, int(current_item['id'])))
                            st.session_state["msg_affect"] = "Modifications enregistrées !"
                            st.rerun()
                            
                        if col_btn2.form_submit_button("Retirer l'article"):
                            run_query("DELETE FROM affectations WHERE id=?", (int(current_item['id']),))
                            st.rerun()
                
                if "msg_affect" in st.session_state:
                    st.success(st.session_state["msg_affect"])
                    del st.session_state["msg_affect"]
            else:
                st.info("Ce bureau est vide.")
    else:
        st.warning("Créez d'abord des bureaux et des mobiliers.")
# ----------------- ONGLET 4 : EXPORT & GLOBAL -----------------
with tab_export:
    st.header("Tableau de bord global")
    
    # =========================================================
    # TABLEAU 1 : LES TOTAUX (Affiche TOUT le catalogue, même à 0)
    # =========================================================
    st.subheader("📈 Total des mobiliers (Catalogue complet)")
    
    query_totaux = """
        SELECT 
            m.id as ID, 
            m.nom as Article, 
            IFNULL(SUM(a.quantite), 0) as Total_Affecte
        FROM mobiliers m
        LEFT JOIN affectations a ON m.id = a.mobilier_id
        GROUP BY m.id, m.nom
        ORDER BY Total_Affecte DESC, m.nom ASC
    """
    totaux_data = run_query(query_totaux, fetch=True)
    
    if totaux_data:
        df_totaux = pd.DataFrame(totaux_data)
        
        # Forcer la colonne en format numérique
        df_totaux['Total_Affecte'] = pd.to_numeric(df_totaux['Total_Affecte'])
        
        # Affichage du tableau uniquement, occupant toute la largeur
        st.dataframe(df_totaux, use_container_width=True, hide_index=True)
    else:
        st.info("Le catalogue est vide.")

    st.markdown("---")
    
    # =========================================================
    # TABLEAU 2 : LE DETAIL (Affiche UNIQUEMENT ce qui est dans les bureaux)
    # =========================================================
    st.subheader("📋 Détail des affectations par bureau")
    
    query_global = """
        SELECT 
            b.nom as Bureau, 
            m.id as ID, 
            m.nom as Article, 
            a.quantite as Quantite_Dans_Bureau, 
            a.observation as Observation
        FROM affectations a
        JOIN bureaux b ON a.bureau_id = b.id
        JOIN mobiliers m ON a.mobilier_id = m.id
        ORDER BY b.nom, m.nom
    """
    global_data = run_query(query_global, fetch=True)
    
    if global_data:
        df_global = pd.DataFrame(global_data)
        
        col_f1, col_f2 = st.columns(2)
        filtre_bureau = col_f1.multiselect("Filtrer par Bureau", df_global['Bureau'].unique())
        filtre_article = col_f2.multiselect("Filtrer par Article", df_global['Article'].unique())
        
        df_display = df_global.copy()
        if filtre_bureau:
            df_display = df_display[df_display['Bureau'].isin(filtre_bureau)]
        if filtre_article:
            df_display = df_display[df_display['Article'].isin(filtre_article)]
            
        st.dataframe(df_display, use_container_width=True, hide_index=True)
        
        st.markdown("---")
        col_ex1, col_ex2 = st.columns(2)
        
        # Excel
        output_excel = io.BytesIO()
        with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
            df_display.to_excel(writer, index=False, sheet_name='Détail par Bureau')
            if totaux_data:
                df_totaux.to_excel(writer, index=False, sheet_name='Totaux du Catalogue')
                
        excel_data = output_excel.getvalue()
        
        col_ex1.download_button(
            label="📥 Télécharger en Excel (.xlsx)",
            data=excel_data,
            file_name="Inventaire_Complet.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary"
        )
        
        # CSV
        csv_data = df_display.to_csv(index=False, sep=';').encode('utf-8-sig')
        col_ex2.download_button(
            label="📥 Télécharger le détail en CSV",
            data=csv_data,
            file_name="Inventaire_Detail.csv",
            mime="text/csv"
        )
# ----------------- ONGLET 5 : CONTRÔLE & LIVRAISON -----------------
with tab_livraison:
    st.header("📦 Contrôle de Réception et Conformité")
    
    liste_mob = run_query("SELECT id, nom FROM mobiliers ORDER BY id", fetch=True)
    
    if liste_mob:
        dict_mob = {f"{m['id']} - {m['nom']}": m['id'] for m in liste_mob}
        choix_mob = st.selectbox("Sélectionnez le mobilier à contrôler", list(dict_mob.keys()))
        id_selectionne = dict_mob[choix_mob]
        
        mob_data = run_query("SELECT * FROM mobiliers WHERE id = ?", (id_selectionne,), fetch=True)[0]
        
        st.divider()
        
        # --- INTERFACE 1 : QUANTITÉS ---
        st.subheader("📊 État de la livraison")
        col_q1, col_q2, col_q3 = st.columns([1, 1, 2])
        
        with col_q1:
            st.metric("Qté Demandée", mob_data['quantite_demandee'])
        
        with st.form("form_quantites"):
            col_in1, col_in2 = st.columns(2)
            qte_livree = col_in1.number_input("Quantité Livrée", min_value=0, value=int(mob_data['quantite_livree']))
            obs_gen = col_in2.text_area("Observations générales", value=mob_data['observation'] if mob_data['observation'] else "")
            
            if st.form_submit_button("Enregistrer les quantités", type="primary"):
                run_query("UPDATE mobiliers SET quantite_livree = ?, observation = ? WHERE id = ?", 
                         (qte_livree, obs_gen, id_selectionne))
                st.success("Informations de livraison mises à jour !")
                st.rerun()

        st.divider()

        # --- INTERFACE 2 : CHECKLIST (Seulement si Qté livrée >= 1) ---
        if int(mob_data['quantite_livree']) >= 1:
            st.subheader("✅ Conformité des caractéristiques")
            
            descriptions = run_query("SELECT * FROM descriptions WHERE mobilier_id = ?", (id_selectionne,), fetch=True)
            
            if descriptions:
                options = ["Non vérifié", "Conforme", "Non conforme"]
                
                # 1. INITIALISATION PROPRE DE LA MÉMOIRE (SESSION_STATE)
                # On charge les valeurs de la base de données AVANT de dessiner les boutons
                for d in descriptions:
                    cle = f"desc_{d['id']}"
                    if cle not in st.session_state:
                        st.session_state[cle] = d['est_conforme'] if d['est_conforme'] in options else "Non vérifié"

                # 2. BOUTON MAGIQUE
                if st.button("🌟 Marquer TOUTES les descriptions comme 'Conforme'"):
                    run_query("UPDATE descriptions SET est_conforme = 'Conforme' WHERE mobilier_id = ?", (id_selectionne,))
                    
                    # On met à jour la mémoire
                    for d in descriptions:
                        st.session_state[f"desc_{d['id']}"] = "Conforme"
                        
                    st.success("L'ensemble de l'article a été validé conforme !")
                    st.rerun()
                    
                st.info("Ou vérifiez point par point :")
                
                # 3. LE FORMULAIRE DÉTAILLÉ
                with st.form("form_conformite"):
                    for d in descriptions:
                        col_txt, col_choix = st.columns([3, 1])
                        col_txt.write(f"• {d['texte_description']}")
                        
                        # LE SECRET EST ICI : Plus de paramètre 'index' !
                        # Streamlit va automatiquement lire et écrire dans st.session_state[key]
                        col_choix.selectbox(
                            "Statut", 
                            options, 
                            key=f"desc_{d['id']}"
                        )
                    
                    st.write("")
                    if st.form_submit_button("Enregistrer le contrôle détaillé"):
                        for d in descriptions:
                            # On récupère la valeur directement depuis la mémoire
                            nouvelle_valeur = st.session_state[f"desc_{d['id']}"]
                            run_query("UPDATE descriptions SET est_conforme = ? WHERE id = ?", (nouvelle_valeur, d['id']))
                        st.success("Contrôle détaillé enregistré !")
                        st.rerun()
            else:
                st.warning("Aucune description technique n'est rattachée à cet article.")
        else:
            st.info("Veuillez saisir une 'Quantité Livrée' d'au moins 1 ci-dessus pour activer la checklist de conformité.")

        st.divider()

        # --- INTERFACE 3 : RAPPORTS (EXCEL & PDF) ---
        st.subheader("📄 Générer un rapport de conformité")
        st.write("Ce rapport inclut tous les articles ayant été réceptionnés (Qté livrée >= 1).")
        
        query_export = """
            SELECT m.nom as Article, m.quantite_demandee as Qte_Dem, m.quantite_livree as Qte_Liv, m.observation as Obs,
                   d.texte_description as Description, d.est_conforme as Statut
            FROM mobiliers m
            JOIN descriptions d ON m.id = d.mobilier_id
            WHERE m.quantite_livree >= 1
            ORDER BY m.id
        """
        data_export = run_query(query_export, fetch=True)
        
        if data_export:
            df_export = pd.DataFrame(data_export)
            col_ex_xl, col_ex_pdf = st.columns(2)
            
            # 1. GÉNÉRATION EXCEL
            import io
            output_excel = io.BytesIO()
            with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
                df_export.to_excel(writer, index=False, sheet_name='Rapport de Conformité')
            
            col_ex_xl.download_button(
                label="📥 Télécharger le rapport (EXCEL)",
                data=output_excel.getvalue(),
                file_name="Rapport_Conformite_Livraison.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
            
            st.divider()

        # --- INTERFACE 3 : RAPPORTS (EXCEL & PDF) ---
        st.subheader("📄 Générer un rapport de conformité")
        
        # 1. LA REQUÊTE SQL (On ajoute m.id pour le PDF)
        query_export = """
            SELECT m.id as ID_Article, m.nom as Article, m.quantite_demandee as Qte_Dem, 
                   m.quantite_livree as Qte_Liv, m.observation as Obs,
                   d.texte_description as Description, d.est_conforme as Statut
            FROM mobiliers m
            JOIN descriptions d ON m.id = d.mobilier_id
            WHERE m.quantite_livree >= 1
            ORDER BY m.id
        """
        data_export = run_query(query_export, fetch=True)
        
        if data_export:
            df_export = pd.DataFrame(data_export)
            col_ex_xl, col_ex_pdf = st.columns(2)
            
            # --- GÉNÉRATION EXCEL ---
            import io
            output_excel = io.BytesIO()
            with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
                df_export.to_excel(writer, index=False, sheet_name='Rapport de Conformité')
            
            col_ex_xl.download_button(
                label="📥 Rapport EXCEL",
                data=output_excel.getvalue(),
                file_name="Rapport_Conformite.xlsx",
                use_container_width=True
            )
            
# --- GÉNÉRATION PDF (FORMAT : Article X : Nom) ---
            try:
                from fpdf import FPDF
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("helvetica", 'B', 16)
                pdf.cell(0, 10, txt="RAPPORT DE CONFORMITE", ln=True, align='C')
                pdf.ln(10)

                # Groupement par ID et Nom pour l'affichage
                for (id_art, nom_art), group in df_export.groupby(["ID_Article", "Article"]):
                    # Entête Article avec le nouveau format demandé
                    pdf.set_font("helvetica", 'B', 12)
                    pdf.set_fill_color(240, 240, 240)
                    
                    # MODIFICATION ICI : Format "Article X : NOM"
                    txt_header = f"Article {id_art} : {nom_art}"
                    
                    pdf.cell(0, 10, txt=txt_header.encode('latin-1', 'ignore').decode('latin-1'), ln=True, fill=True)
                    
                    # Quantités
                    pdf.set_font("helvetica", 'I', 10)
                    pdf.cell(0, 7, txt=f"Demande : {group['Qte_Dem'].iloc[0]} | Livre : {group['Qte_Liv'].iloc[0]}", ln=True)
                    
                    # Checklist avec couleurs
                    pdf.set_font("helvetica", '', 9)
                    for _, row in group.iterrows():
                        # Couleur selon le statut
                        if row['Statut'] == "Non conforme":
                            pdf.set_text_color(200, 0, 0) # Rouge
                        elif row['Statut'] == "Conforme":
                            pdf.set_text_color(0, 120, 0) # Vert
                        else:
                            pdf.set_text_color(0, 0, 0) # Noir
                            
                        txt_desc = f"  [{row['Statut']}] {row['Description']}"
                        pdf.multi_cell(0, 6, txt=txt_desc.encode('latin-1', 'ignore').decode('latin-1'))
                        pdf.set_text_color(0, 0, 0) # Reset noir
                    pdf.ln(5)

                pdf_bytes = pdf.output(dest='S')
                if isinstance(pdf_bytes, str): pdf_bytes = pdf_bytes.encode('latin-1')
                    
                col_ex_pdf.download_button(
                    label="📥 Rapport PDF (Article X : Nom)",
                    data=pdf_bytes,
                    file_name="Rapport_Conformite_Final.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as e:
                col_ex_pdf.error(f"Erreur PDF : {e}")

        else:
            st.info("Aucun article n'a été réceptionné pour le moment. Renseignez des quantités livrées pour générer le rapport.")

    else:
        st.info("Le catalogue est vide.")