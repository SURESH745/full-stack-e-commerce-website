from django.contrib import admin
from django.contrib.auth import get_user_model
from django.http import HttpResponse
import csv
from .models import UserProfile
from orders.models import Order

User = get_user_model()


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'city', 'country')


@admin.action(description='Export selected users to CSV')
def export_users_csv(modeladmin, request, queryset):
    meta = User._meta
    field_names = ['id', 'username', 'email', 'is_active', 'is_staff', 'date_joined', 'last_login']

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename=users.csv'
    writer = csv.writer(response)
    writer.writerow(field_names + ['order_count'])

    for obj in queryset:
        order_count = Order.objects.filter(user=obj).count()
        writer.writerow([getattr(obj, field) for field in field_names] + [order_count])
    return response


class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'is_active', 'is_staff', 'last_login', 'order_count')
    search_fields = ('username', 'email')
    list_filter = ('is_staff', 'is_active')
    actions = [export_users_csv]

    @admin.display(description='Order Count')
    def order_count(self, obj):
        return Order.objects.filter(user=obj).count()

    class OrderInline(admin.TabularInline):
        model = Order
        fk_name = 'user'
        fields = ('id', 'total_price', 'status', 'created_at')
        readonly_fields = ('id', 'total_price', 'status', 'created_at')
        extra = 0

    inlines = [OrderInline]

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('export_all/', self.admin_site.admin_view(self.export_all_users_csv), name='users_export_all'),
        ]
        return custom_urls + urls

    def export_all_users_csv(self, request):
        queryset = User.objects.all()
        return export_users_csv(self, request, queryset)


admin.site.unregister(User)
admin.site.register(User, UserAdmin)
