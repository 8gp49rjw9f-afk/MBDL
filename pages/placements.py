from datetime import datetime

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QHeaderView
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont

from database import get_connection

from pages.placement_dialog import (
    PlacementDialog,
    PlacementEditDialog
)

from pages.separateur_dialog import SeparateurDialog


# Colonnes du tableau, dans l'ordre d'affichage
COLONNE_VALEUR = 6
COLONNE_PROFIT = 7
COLONNE_SEPARATION = 8
COLONNE_MAXIMUM = 9
COLONNE_ACCOMPLI = 10
COLONNE_ACTIONS = 11

# Marge interieure des cellules Institution et Nom : c'est
# elle qui cree le meme espace vide qu'apres la colonne Actions.
MARGE_INSTITUTION = 40

# Largeur de la colonne Actions, comme dans Patrimoine
LARGEUR_ACTIONS = 150

# Largeur de la colonne vide de separation
LARGEUR_SEPARATION = 1

# Espace entre les boutons de la colonne Actions
ESPACE_ACTIONS = 4


class PlacementsPage(QWidget):

    def __init__(self):

        super().__init__()

        layout = QVBoxLayout()

        # =========================
        # TITRE
        # =========================

        titre = QLabel(
            "Placements"
        )

        titre.setStyleSheet(
            "font-size:28px;font-weight:bold;"
        )

        layout.addWidget(
            titre
        )

        # =========================
        # TABLEAU
        # =========================

        self.table = QTableWidget()

        self.table.setColumnCount(
            12
        )

        self.table.setHorizontalHeaderLabels(
            [
                "Type",
                "Date début",
                "Date fin",
                "Institution",
                "Nom",
                "Initial",
                "Valeur actuelle ✎",
                "% Profit",
                "",
                "Maximum",
                "% accompli",
                "Actions"
            ]
        )

        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeToContents
        )

        # Institution : largeur selon le contenu, plus une marge
        # interieure pour aerer la colonne.
        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeToContents
        )

        # Nom : il absorbe l'espace restant du tableau, ce qui
        # supprime la bande vide a droite de la derniere colonne.
        header.setSectionResizeMode(
            4,
            QHeaderView.Stretch
        )

        for i in range(5, 12):

            header.setSectionResizeMode(
                i,
                QHeaderView.ResizeToContents
            )

        # Colonne vide : largeur fixe, pas de contenu, elle sert
        # seulement a separer visuellement % Profit de Maximum.
        header.setSectionResizeMode(
            COLONNE_SEPARATION,
            QHeaderView.Fixed
        )

        self.table.setColumnWidth(
            COLONNE_SEPARATION,
            LARGEUR_SEPARATION
        )

        # Colonne Actions : largeur fixe, meme gabarit que la
        # page Patrimoine (↑ ↓ Edit X).
        header.setSectionResizeMode(
            COLONNE_ACTIONS,
            QHeaderView.Fixed
        )

        self.table.setColumnWidth(
            COLONNE_ACTIONS,
            LARGEUR_ACTIONS
        )

        layout.addWidget(
            self.table
        )

        # =========================
        # BOUTONS AJOUT
        # =========================

        boutons_ajout = QHBoxLayout()

        bouton = QPushButton(
            "+ Ajouter un placement"
        )

        bouton.clicked.connect(
            self.ouvrir_dialog
        )

        bouton_separateur = QPushButton(
            "+ Ajouter un séparateur"
        )

        bouton_separateur.clicked.connect(
            self.ouvrir_dialog_separateur
        )

        boutons_ajout.addWidget(
            bouton
        )

        boutons_ajout.addWidget(
            bouton_separateur
        )

        layout.addLayout(
            boutons_ajout
        )

        # =========================
        # TOTAUX
        # =========================

        self.total_initial = QLabel()
        self.total_initial.setStyleSheet("font-size:16px;")

        self.total = QLabel()
        self.total.setStyleSheet("font-size:20px;font-weight:bold;")

        layout.addWidget(self.total_initial)
        layout.addWidget(self.total)

        self.setLayout(
            layout
        )

        # Reference du/des montants par identifiant, pour
        # recalculer les colonnes sans relire la base.
        self.montants = {}

        self.table.cellChanged.connect(self.valeur_modifiee)

        self.charger()

    # =========================
    # FORMAT MONTANT
    # =========================

    def formater_montant(
        self,
        valeur
    ):

        try:

            texte = (
                f"{float(valeur):,.2f}"
                .replace(",", " ")
                .replace(".", ",")
            )

            return texte + " $"

        except:

            return "0,00 $"

    # =========================
    # CONVERSION
    # =========================

    def convertir(
        self,
        valeur
    ):

        try:

            return float(
                str(valeur)
                .replace(" ", "")
                .replace(",", ".")
                .replace("$", "")
                .replace("%", "")
            )

        except:

            return 0

    # =========================
    # AJOUT
    # =========================

    def ouvrir_dialog(
        self
    ):

        dialog = PlacementDialog()

        if dialog.exec():

            conn = get_connection()

            cursor = conn.cursor()

            if dialog.aucune_date_fin.isChecked():

                date_fin = None

            else:

                date_fin = dialog.date_fin.date().toString(
                    "yyyy-MM-dd"
                )

            cursor.execute(
                """
                SELECT COUNT(*)

                FROM placements
                """
            )

            position = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO placements

                (
                type_ligne,
                date_inscription,
                date_fin,
                institution,
                nom,
                montant_initial,
                valeur_actuelle,
                maximum,
                position
                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,

                (
                    dialog.type_ligne.currentText(),

                    dialog.date_inscription.date().toString(
                        "yyyy-MM-dd"
                    ),

                    date_fin,

                    dialog.institution.text(),

                    dialog.nom.text(),

                    self.convertir(
                        dialog.montant_initial.text()
                    ),

                    self.convertir(
                        dialog.valeur_actuelle.text()
                    ),

                    dialog.obtenir_maximum(),

                    position
                )
            )

            conn.commit()

            conn.close()

            self.charger()

    # =========================
    # AJOUT SEPARATEUR
    # =========================

    def ouvrir_dialog_separateur(
        self
    ):

        dialog = SeparateurDialog()

        if dialog.exec():

            conn = get_connection()

            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT COUNT(*)

                FROM placements
                """
            )

            position = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO placements

                (
                type_ligne,
                nom,
                position,
                est_separateur
                )

                VALUES ('', ?, ?, 1)
                """,

                (
                    dialog.nom.text(),

                    position
                )
            )

            conn.commit()

            conn.close()

            self.charger()

    # =========================
    # CHARGEMENT
    # =========================

    def charger(
        self
    ):

        self.table.blockSignals(
            True
        )

        annee = str(
            datetime.now().year
        )

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT

            id,
            type_ligne,
            date_inscription,
            date_fin,
            institution,
            nom,
            montant_initial,
            valeur_actuelle,
            maximum,
            est_separateur

            FROM placements

            ORDER BY position, id
            """
        )

        placements = cursor.fetchall()

        conn.close()

        self.table.clearSpans()

        self.table.setRowCount(
            0
        )

        self.montants = {}

        total = 0

        total_initial = 0

        for placement in placements:

            row = self.table.rowCount()

            self.table.insertRow(
                row
            )

            (
                identifiant,
                type_ligne,
                date1,
                date2,
                institution,
                nom,
                initial,
                actuel,
                maximum,
                est_separateur

            ) = placement

            if est_separateur:

                self.table.setSpan(
                    row,
                    0,
                    1,
                    11
                )

                item = QTableWidgetItem(
                    nom
                )

                item.setData(
                    Qt.UserRole,
                    identifiant
                )

                item.setTextAlignment(
                    Qt.AlignCenter
                )

                item.setBackground(
                    QColor(
                        210,
                        210,
                        210
                    )
                )

                police = QFont()

                police.setBold(
                    True
                )

                item.setFont(
                    police
                )

                item.setFlags(
                    Qt.ItemIsEnabled
                )

                self.table.setItem(
                    row,
                    0,
                    item
                )

                self.creer_actions(
                    row,
                    identifiant
                )

                self.table.setRowHeight(
                    row,
                    22
                )

                continue

            initial = initial or 0

            actuel = actuel or 0

            maximum = maximum or 0

            type_ligne = type_ligne or "Autre"

            # On garde les montants pour pouvoir recalculer
            # les colonnes sans relire la base.
            self.montants[identifiant] = {
                "initial": initial,
                "actuel": actuel,
                "maximum": maximum
            }

            total += actuel

            total_initial += initial

            valeurs = [
                type_ligne,
                date1 or "",
                date2 if date2 else "aucune",
                institution,
                nom,
                self.formater_montant(initial),
                self.formater_montant(actuel),
                self.texte_profit(initial, actuel),
                "",
                self.formater_montant(maximum) if maximum > 0 else "aucun",
                self.texte_progression(initial, actuel, maximum)
            ]

            for colonne, valeur in enumerate(valeurs):

                item = QTableWidgetItem(
                    valeur
                )

                # Chaque cellule de la ligne porte l'identifiant
                # de l'entree dans la base : la correspondance ne
                # peut plus se decaler, meme avec des separateurs.
                item.setData(
                    Qt.UserRole,
                    identifiant
                )

                if colonne != COLONNE_VALEUR:

                    item.setFlags(
                        Qt.ItemIsEnabled
                    )

                else:

                    item.setFlags(
                        Qt.ItemIsEnabled | Qt.ItemIsEditable
                    )

                    item.setToolTip(
                        "Valeur modifiable directement"
                    )

                if colonne == 2 and not date2:

                    item.setBackground(
                        QColor(
                            235,
                            235,
                            235
                        )
                    )

                if colonne == COLONNE_MAXIMUM and maximum <= 0:

                    item.setBackground(
                        QColor(
                            235,
                            235,
                            235
                        )
                    )

                self.table.setItem(
                    row,
                    colonne,
                    item
                )

            self.creer_actions(
                row,
                identifiant
            )

        self.table.blockSignals(
            False
        )

        self.total_initial.setText(
            f"Total des montants initiaux : {self.formater_montant(total_initial)}"
        )

        self.total.setText(
            f"Total des montants actuels : {self.formater_montant(total)}"
        )

    # =========================
    # CALCULS AFFICHES
    # =========================

    def texte_profit(
        self,
        initial,
        actuel
    ):

        profit = 0

        if initial > 0:

            profit = (
                actuel - initial
            ) / initial * 100

        return f"{profit:.2f} %"

    def texte_progression(
        self,
        initial,
        actuel,
        maximum
    ):

        progression = 0

        # Sans maximum superieur au montant initial, il n'y a
        # pas de progression possible : on n'affiche rien.
        if maximum > initial and maximum > 0:

            progression = (
                (actuel - initial) / (maximum - initial)
            ) * 100

            if progression < 0:

                progression = 0

            if progression > 100:

                progression = 100

        else:

            return "—"

        return f"{progression:.2f} %"

    # =========================
    # ACTIONS
    # =========================

    def creer_actions(
        self,
        row,
        identifiant
    ):

        actions = QWidget()

        actions_layout = QHBoxLayout()

        actions_layout.setContentsMargins(
            0,
            0,
            0,
            0
        )

        # Meme espace entre chaque bouton : ↑ ↓ Edit X
        actions_layout.setSpacing(
            ESPACE_ACTIONS
        )

        monter = QPushButton(
            "↑"
        )

        monter.setFixedWidth(
            25
        )

        monter.clicked.connect(
            lambda checked=False:
            self.monter(
                identifiant
            )
        )

        descendre = QPushButton(
            "↓"
        )

        descendre.setFixedWidth(
            25
        )

        descendre.clicked.connect(
            lambda checked=False:
            self.descendre(
                identifiant
            )
        )

        modifier = QPushButton(
            "Edit"
        )

        modifier.setFixedWidth(
            45
        )

        modifier.clicked.connect(
            lambda checked=False:
            self.modifier(
                identifiant
            )
        )

        supprimer = QPushButton(
            "X"
        )

        supprimer.setFixedWidth(
            25
        )

        supprimer.clicked.connect(
            lambda checked=False:
            self.supprimer(
                identifiant
            )
        )

        actions_layout.addWidget(
            monter
        )

        actions_layout.addWidget(
            descendre
        )

        actions_layout.addWidget(
            modifier
        )

        actions_layout.addWidget(
            supprimer
        )

        actions.setLayout(
            actions_layout
        )

        self.table.setCellWidget(
            row,
            COLONNE_ACTIONS,
            actions
        )

    # =========================
    # MODIFICATION VALEUR ACTUELLE
    # =========================

    def valeur_modifiee(
        self,
        row,
        column
    ):

        if column != COLONNE_VALEUR:

            return

        item = self.table.item(
            row,
            column
        )

        if item is None:

            return

        identifiant = self.identifiant_ligne(
            row
        )

        if identifiant is None:

            return

        nouvelle_valeur = self.convertir(
            item.text()
        )

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE placements

            SET valeur_actuelle = ?

            WHERE id = ?
            """,
            (
                nouvelle_valeur,
                identifiant
            )
        )

        conn.commit()

        conn.close()

        montants = self.montants.get(
            identifiant
        )

        if montants is not None:

            montants["actuel"] = nouvelle_valeur

        # La cellule est reformatee et les colonnes calculees
        # sont mises a jour sur place : pas de rechargement,
        # la saisie reste fluide.
        self.rafraichir_ligne(
            row,
            identifiant
        )

        self.rafraichir_totaux()

    # =========================
    # IDENTIFIANT D'UNE LIGNE
    # =========================

    def identifiant_ligne(
        self,
        row
    ):

        """
        Retrouve l'identifiant de la base a partir de la
        position reelle de la ligne dans le tableau. On le lit
        dans la premiere cellule, ou il est range dans UserRole.
        """

        for colonne in range(
            self.table.columnCount()
        ):

            item = self.table.item(
                row,
                colonne
            )

            if item is None:

                continue

            if colonne == COLONNE_SEPARATION:

                continue

            identifiant = item.data(
                Qt.UserRole
            )

            if identifiant is not None:

                return identifiant

        return None

    # =========================
    # RAFRAICHISSEMENT D'UNE LIGNE
    # =========================

    def rafraichir_ligne(
        self,
        row,
        identifiant
    ):

        montants = self.montants.get(
            identifiant
        )

        if montants is None:

            return

        initial = montants["initial"]

        actuel = montants["actuel"]

        maximum = montants["maximum"]

        self.table.blockSignals(
            True
        )

        item = self.table.item(
            row,
            COLONNE_VALEUR
        )

        if item is not None:

            item.setText(
                self.formater_montant(actuel)
            )

        item_profit = self.table.item(
            row,
            COLONNE_PROFIT
        )

        if item_profit is not None:

            item_profit.setText(
                self.texte_profit(
                    initial,
                    actuel
                )
            )

        item_progression = self.table.item(
            row,
            COLONNE_ACCOMPLI
        )

        if item_progression is not None:

            item_progression.setText(
                self.texte_progression(
                    initial,
                    actuel,
                    maximum
                )
            )

        self.table.blockSignals(
            False
        )

    # =========================
    # RAFRAICHISSEMENT DES TOTAUX
    # =========================

    def rafraichir_totaux(
        self
    ):

        """
        Recalcule les deux totaux a partir des montants
        vraiment enregistres dans la base.
        """

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
            SUM(montant_initial),
            SUM(valeur_actuelle)

            FROM placements

            WHERE est_separateur = 0
            """
        )

        resultat = cursor.fetchone()

        conn.close()

        total_initial = 0
        total = 0

        if resultat is not None:

            total_initial = resultat[0] or 0

            total = resultat[1] or 0

        self.total_initial.setText(
            f"Total des montants initiaux : {self.formater_montant(total_initial)}"
        )

        self.total.setText(
            f"Total des montants actuels : {self.formater_montant(total)}"
        )

    # =========================
    # MONTER
    # =========================

    def monter(
        self,
        identifiant
    ):

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT position

            FROM placements

            WHERE id = ?
            """,
            (
                identifiant,
            )
        )

        actuel = cursor.fetchone()

        if actuel is None:

            conn.close()

            return

        position = actuel[0]

        if position <= 0:

            conn.close()

            return

        cursor.execute(
            """
            UPDATE placements

            SET position = position + 1

            WHERE position = ?
            """,
            (
                position - 1,
            )
        )

        cursor.execute(
            """
            UPDATE placements

            SET position = ?

            WHERE id = ?
            """,
            (
                position - 1,
                identifiant
            )
        )

        conn.commit()

        conn.close()

        self.charger()

    # =========================
    # DESCENDRE
    # =========================

    def descendre(
        self,
        identifiant
    ):

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT position

            FROM placements

            WHERE id = ?
            """,
            (
                identifiant,
            )
        )

        actuel = cursor.fetchone()

        if actuel is None:

            conn.close()

            return

        position = actuel[0]

        cursor.execute(
            """
            SELECT COUNT(*)

            FROM placements
            """
        )

        nombre = cursor.fetchone()[0]

        if position >= nombre - 1:

            conn.close()

            return

        cursor.execute(
            """
            UPDATE placements

            SET position = position - 1

            WHERE position = ?
            """,
            (
                position + 1,
            )
        )

        cursor.execute(
            """
            UPDATE placements

            SET position = ?

            WHERE id = ?
            """,
            (
                position + 1,
                identifiant
            )
        )

        conn.commit()

        conn.close()

        self.charger()

    # =========================
    # MODIFIER
    # =========================

    def modifier(
        self,
        identifiant
    ):

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT

            id,
            type_ligne,
            date_inscription,
            date_fin,
            institution,
            nom,
            montant_initial,
            valeur_actuelle,
            maximum,
            est_separateur

            FROM placements

            WHERE id = ?
            """,
            (
                identifiant,
            )
        )

        placement = cursor.fetchone()

        conn.close()

        if placement is None:

            return

        if placement[9]:

            dialog = SeparateurDialog(
                placement[5]
            )

            if dialog.exec():

                conn = get_connection()

                cursor = conn.cursor()

                cursor.execute(
                    """
                    UPDATE placements

                    SET nom = ?

                    WHERE id = ?
                    """,
                    (
                        dialog.nom.text(),
                        identifiant
                    )
                )

                conn.commit()

                conn.close()

                self.charger()

            return

        dialog = PlacementEditDialog(
            placement,
            self
        )

        if dialog.exec():

            conn = get_connection()

            cursor = conn.cursor()

            if dialog.aucune_date_fin.isChecked():

                date_fin = None

            else:

                date_fin = dialog.date_fin.date().toString(
                    "yyyy-MM-dd"
                )

            cursor.execute(
                """
                UPDATE placements

                SET

                type_ligne = ?,

                date_inscription = ?,

                date_fin = ?,

                institution = ?,

                nom = ?,

                montant_initial = ?,

                valeur_actuelle = ?,

                maximum = ?

                WHERE id = ?
                """,

                (
                    dialog.type_ligne.currentText(),

                    dialog.date_inscription.date().toString(
                        "yyyy-MM-dd"
                    ),

                    date_fin,

                    dialog.institution.text(),

                    dialog.nom.text(),

                    self.convertir(
                        dialog.montant_initial.text()
                    ),

                    self.convertir(
                        dialog.valeur_actuelle.text()
                    ),

                    dialog.obtenir_maximum(),

                    identifiant
                )
            )

            conn.commit()

            conn.close()

            self.charger()

    # =========================
    # SUPPRIMER
    # =========================

    def supprimer(
        self,
        identifiant
    ):

        confirmation = QMessageBox.question(
            self,
            "Suppression",
            "Supprimer cette ligne ?"
        )

        if confirmation == QMessageBox.Yes:

            conn = get_connection()

            cursor = conn.cursor()

            cursor.execute(
                """
                DELETE FROM placements

                WHERE id = ?
                """,
                (
                    identifiant,
                )
            )

            conn.commit()

            conn.close()

            self.reorganiser_positions()

            self.charger()

    # =========================
    # REORGANISER POSITIONS
    # =========================

    def reorganiser_positions(
        self
    ):

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id

            FROM placements

            ORDER BY position
            """
        )

        lignes = cursor.fetchall()

        for index, ligne in enumerate(lignes):

            cursor.execute(
                """
                UPDATE placements

                SET position = ?

                WHERE id = ?
                """,
                (
                    index,
                    ligne[0]
                )
            )

        conn.commit()

        conn.close()
