from django.contrib import admin
from .models import Todo, Profile

@admin.register(Todo)
class TodoAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'priority', 'status', 'due_date', 'created_at')
    list_filter = ('status', 'priority', 'due_date', 'category')
    search_fields = ('title', 'description', 'category', 'user__username')
    ordering = ('-created_at',)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number', 'photo')
    search_fields = ('user__username', 'phone_number')
