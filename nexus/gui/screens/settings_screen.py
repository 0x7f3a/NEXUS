"""Settings screen bound to the TOML configuration."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from nexus.desktop.context import AppContext
from nexus.desktop.theme import COLORS, SPACE
from nexus.desktop.workers import FunctionWorker
from nexus.gui.widgets import (
    Banner,
    Card,
    ScrollPage,
    ghost_button,
    muted,
    primary_button,
    secondary_button,
)
from nexus.recommender.ranking import resolve_ranker


class SettingsScreen(ScrollPage):
    settings_saved = Signal()

    def __init__(self, context: AppContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self._worker: FunctionWorker | None = None

        self.content.addWidget(self._heading())
        self.status = Banner("", "info")
        self.content.addWidget(self.status)

        # Appearance
        appearance = self._card("Appearance", "NEXUS uses a single, deliberate dark identity.")
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Obsidian — black, gold and grey", "dark")
        self.theme_combo.setEnabled(False)
        appearance.body().addWidget(self._row("Theme", "The NEXUS design system is fixed for consistency.", self.theme_combo))
        self.content.addWidget(appearance)

        # Recommendation engine
        engine = self._card(
            "Recommendation engine",
            "Inference is local. The deterministic baseline needs no model files.",
        )
        self.max_recs = QSpinBox()
        self.max_recs.setRange(1, 25)
        self.max_recs.setValue(context.settings.max_recommendations_per_node)
        engine.body().addWidget(self._row("Recommendations per stage", "Higher values add more candidates.", self.max_recs))

        self.min_score = QDoubleSpinBox()
        self.min_score.setRange(0.0, 0.95)
        self.min_score.setSingleStep(0.05)
        self.min_score.setDecimals(2)
        self.min_score.setValue(context.settings.min_recommendation_score)
        engine.body().addWidget(self._row("Minimum score", "Tools below this normalised score are hidden.", self.min_score))

        self.semantic_combo = QComboBox()
        self.semantic_combo.addItem("Auto (token overlap)", "auto")
        self.semantic_combo.addItem("Token overlap (deterministic)", "token")
        self.semantic_combo.addItem("Sentence Transformers (optional)", "sentence-transformers")
        index = self.semantic_combo.findData(context.settings.semantic_backend)
        self.semantic_combo.setCurrentIndex(max(0, index))
        engine.body().addWidget(
            self._row(
                "Semantic backend",
                "Runs locally. Requires the optional 'semantic' dependencies and a downloaded model.",
                self.semantic_combo,
            )
        )

        model_row = QWidget()
        model_layout = QHBoxLayout(model_row)
        model_layout.setContentsMargins(0, 0, 0, 0)
        model_layout.setSpacing(6)
        self.model_edit = QLineEdit(context.settings.ranking_model)
        self.model_edit.setPlaceholderText("No trained model — deterministic weighting")
        self.model_edit.textChanged.connect(self._update_model_label)
        browse = secondary_button("Browse")
        browse.clicked.connect(self._browse_model)
        clear = ghost_button("Clear")
        clear.clicked.connect(lambda: self.model_edit.setText(""))
        model_layout.addWidget(self.model_edit, 1)
        model_layout.addWidget(browse)
        model_layout.addWidget(clear)
        engine.body().addWidget(
            self._row("Ranking model", "Optional JSON weights produced by scripts/train_model.py.", model_row)
        )
        self.model_status = QLabel("")
        self.model_status.setProperty("role", "caption")
        engine.body().addWidget(self.model_status)
        self._update_model_label()
        self.content.addWidget(engine)

        # MITRE
        mitre = self._card("MITRE ATT&CK", "A bundled official snapshot keeps NEXUS usable offline.")
        self.network_check = QCheckBox("Allow network access for explicit ATT&CK refresh")
        self.network_check.setChecked(context.settings.allow_network)
        mitre.body().addWidget(self.network_check)

        self.cache_days = QSpinBox()
        self.cache_days.setRange(0, 365)
        self.cache_days.setValue(context.settings.mitre_cache_ttl_days)
        mitre.body().addWidget(self._row("Cache lifetime (days)", "0 keeps the cached download until you clear it.", self.cache_days))

        self.mitre_status = QLabel("")
        self.mitre_status.setProperty("role", "caption")
        mitre.body().addWidget(self.mitre_status)

        buttons = QHBoxLayout()
        self.refresh_button = secondary_button("Refresh snapshot", "refresh")
        self.refresh_button.clicked.connect(self._refresh_mitre)
        self.clear_cache_button = ghost_button("Clear cache")
        self.clear_cache_button.clicked.connect(self._clear_cache)
        buttons.addWidget(self.refresh_button)
        buttons.addWidget(self.clear_cache_button)
        buttons.addStretch(1)
        holder = QWidget()
        holder.setLayout(buttons)
        mitre.body().addWidget(holder)
        self.content.addWidget(mitre)

        # Storage
        storage = self._card("Project storage", "Files are local to your user account. No cloud service is used.")
        for label_text, path in (
            ("Configuration", context.paths.config_file),
            ("Database", context.paths.database_file),
            ("Projects and models", context.paths.data_dir),
            ("Cache", context.paths.cache_dir),
            ("Log", context.paths.log_file),
        ):
            field = QLineEdit(str(path))
            field.setReadOnly(True)
            field.setProperty("role", "mono")
            storage.body().addWidget(self._row(label_text, "", field))
        open_folder = ghost_button("Open data folder", "folder")
        open_folder.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(context.paths.data_dir)))
        )
        storage.body().addWidget(open_folder)
        self.content.addWidget(storage)

        # Behaviour
        behaviour = self._card("Application behaviour", "Autosave writes the open project to the local database.")
        self.autosave = QSpinBox()
        self.autosave.setRange(0, 120)
        self.autosave.setSuffix(" min")
        self.autosave.setValue(context.settings.autosave_interval_minutes)
        behaviour.body().addWidget(
            self._row("Autosave interval", "0 disables autosave. Unsaved graph changes are saved silently.", self.autosave)
        )
        self.content.addWidget(behaviour)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.save_button = primary_button("Save settings")
        self.save_button.clicked.connect(self._save)
        footer.addWidget(self.save_button)
        footer_widget = QWidget()
        footer_widget.setLayout(footer)
        self.content.addWidget(footer_widget)
        self.content.addStretch(1)
        self._refresh_mitre_status()

    # -- building blocks -------------------------------------------------
    def _heading(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        eyebrow = QLabel("CONFIGURATION")
        eyebrow.setProperty("role", "eyebrow")
        title = QLabel("Settings")
        title.setProperty("role", "title")
        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addWidget(muted("Preferences are stored in a documented TOML file under your XDG config directory."))
        return widget

    def _card(self, title: str, subtitle: str) -> Card:
        card = Card(padding=18)
        heading = QLabel(title)
        heading.setProperty("role", "subheading")
        card.body().addWidget(heading)
        card.body().addWidget(muted(subtitle, wrap=True))
        card.body().addSpacing(4)
        return card

    def _row(self, label_text: str, description: str, widget: QWidget) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        texts = QVBoxLayout()
        texts.setSpacing(1)
        label = QLabel(label_text)
        label.setStyleSheet(f"color: {COLORS.text}; font-size: 12px;")
        texts.addWidget(label)
        if description:
            texts.addWidget(muted(description, wrap=True))
        layout.addLayout(texts, 1)
        widget.setMinimumWidth(190)
        widget.setMaximumWidth(420)
        layout.addWidget(widget, 0)
        return row

    # -- actions ---------------------------------------------------------
    def _update_model_label(self) -> None:
        raw = self.model_edit.text().strip()
        ranker = resolve_ranker(Path(raw).expanduser() if raw else None)
        self.model_status.setText(f"Active method: {ranker.method_label}. " + " ".join(ranker.notes))
        self.model_status.setStyleSheet(
            f"color: {COLORS.gold if ranker.trained else COLORS.text_dim}; font-size: 10.5px;"
        )

    def _browse_model(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select ranking model", "", "JSON model (*.json)")
        if path:
            self.model_edit.setText(path)

    def _refresh_mitre_status(self) -> None:
        self.mitre_status.setText(
            f"{self.context.mitre.status_text()} · cache "
            + ("fresh" if self.context.mitre_cache.is_fresh() else "bundled or expired")
        )

    def _refresh_mitre(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self.refresh_button.setEnabled(False)
        self.status.set_message("Downloading the official ATT&CK STIX bundle…", "info")
        self._worker = FunctionWorker(lambda: self.context.mitre.refresh(), self)
        self._worker.finished_ok.connect(self._on_refresh_done)
        self._worker.failed.connect(self._on_refresh_failed)
        self._worker.start()

    def _on_refresh_done(self, result: object) -> None:
        ok, message = result if isinstance(result, tuple) else (False, "Unexpected refresh result.")
        self.refresh_button.setEnabled(True)
        self.status.set_message(message, "success" if ok else "error")
        self._refresh_mitre_status()
        self.settings_saved.emit()

    def _on_refresh_failed(self, message: str) -> None:
        self.refresh_button.setEnabled(True)
        self.status.set_message(f"Refresh failed: {message}", "error")

    def _clear_cache(self) -> None:
        self.context.mitre.clear_cache()
        self.status.set_message("ATT&CK cache cleared. The bundled snapshot is still available.", "success")
        self._refresh_mitre_status()

    def _save(self) -> None:
        settings = self.context.settings
        settings.max_recommendations_per_node = self.max_recs.value()
        settings.min_recommendation_score = round(self.min_score.value(), 2)
        settings.semantic_backend = self.semantic_combo.currentData()
        settings.ranking_model = self.model_edit.text().strip()
        settings.allow_network = self.network_check.isChecked()
        settings.mitre_cache_ttl_days = self.cache_days.value()
        settings.autosave_interval_minutes = self.autosave.value()
        try:
            self.context.save_settings()
        except OSError as exc:
            self.status.set_message(f"Could not write the configuration file: {exc}", "error")
            return
        self.status.set_message("Settings saved. New analyses use these values.", "success")
        self._update_model_label()
        self.settings_saved.emit()
