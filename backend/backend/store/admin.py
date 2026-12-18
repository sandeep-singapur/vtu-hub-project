from django.contrib import admin
from .models import userinfo,Semseter,Subject,Module,Notes,Branch,NoteLike,NoteRating,NoteComment,NoteReport

admin.site.register(userinfo)
admin.site.register(Semseter)
admin.site.register(Subject)
@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('module_number',)
    ordering = ('module_number',)
admin.site.register(Branch)
admin.site.register(NoteLike)
admin.site.register(NoteRating)
admin.site.register(NoteComment)
admin.site.register(NoteReport)





@admin.action(description="Approve selected notes")
def approve_notes(modeladmin, request, queryset):
    queryset.update(status='approved')


@admin.action(description="Reject selected notes")
def reject_notes(modeladmin, request, queryset):
    queryset.update(status='rejected')


@admin.register(Notes)
class NotesAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'uploaded_by',
        'status',
        'uploaded_at'
    )

    list_filter = ('status', 'uploaded_at')

    search_fields = ('title', 'subject_name')

    actions = [approve_notes, reject_notes]
