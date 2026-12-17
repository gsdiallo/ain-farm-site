from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from urllib.parse import urlencode

from .models import GuideEntry, GuideQuestion, GuideVote


@admin.register(GuideEntry)
class GuideEntryAdmin(admin.ModelAdmin):
    list_display = ("question", "slug", "short_label", "answer_mode", "pose", "is_active", "order", "updated_at")
    list_editable = ("is_active", "order")
    list_filter = ("is_active", "answer_mode", "pose")
    search_fields = ("question", "short_label", "keywords", "answer", "slug")
    prepopulated_fields = {"slug": ("question",)}
    readonly_fields = ("updated_at",)
    fieldsets = (
        ("Comprendre la question", {
            "fields": ("question", "short_label", "keywords", "is_active", "order"),
            "description": (
                "Le guide compare la question du visiteur à ces formulations. Séparez les variantes "
                "par des virgules : plus elles ressemblent à la façon dont vos clients parlent, mieux c’est."
            ),
        }),
        ("Répondre", {
            "fields": ("answer_mode", "answer", "pose"),
            "description": (
                "Choisissez « Réponse rédigée » pour un texte libre, ou un mode « en direct » "
                "pour construire la liste depuis le catalogue, les zones de livraison ou les coordonnées."
            ),
        }),
        ("Bouton d’action (facultatif)", {"fields": ("cta_label", "cta_url")}),
        ("Métadonnées", {"fields": ("slug", "updated_at"), "classes": ("collapse",)}),
    )

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        question = (request.GET.get("question") or "").strip()[:180]
        if question:
            initial["question"] = question
            initial["keywords"] = question
            initial["answer"] = (
                "Rédigez ici la réponse validée par AIN Farm. L’équipe peut s’inspirer de cette "
                "question posée par un visiteur dans le journal du guide."
            )
        return initial

    def save_model(self, request, obj, form, change):
        obj.full_clean()
        super().save_model(request, obj, form, change)


@admin.register(GuideQuestion)
class GuideQuestionAdmin(admin.ModelAdmin):
    list_display = (
        "question", "times_asked", "was_answered", "matched_entry", "last_asked_at", "create_entry_link",
    )
    list_filter = ("was_answered", "matched_entry", "last_asked_at")
    search_fields = ("question", "normalized_question")
    readonly_fields = (
        "normalized_question", "question", "matched_entry", "was_answered",
        "times_asked", "first_asked_at", "last_asked_at",
    )
    date_hierarchy = "last_asked_at"

    @admin.display(description="Enrichir le guide")
    def create_entry_link(self, obj):
        url = reverse("admin:guide_guideentry_add")
        query = urlencode({"question": obj.question[:180]})
        return format_html(
            '<a class="addlink" href="{}?{}">Créer une fiche</a>',
            url, query,
        )

    def has_add_permission(self, request):
        return False


@admin.register(GuideVote)
class GuideVoteAdmin(admin.ModelAdmin):
    list_display = ("value", "question", "created_at")
    list_filter = ("value", "created_at")
    search_fields = ("question__question",)
    readonly_fields = ("question", "value", "created_at")

    def has_add_permission(self, request):
        return False
