from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView,TokenRefreshView
from . import views

urlpatterns = [
    path('register/', views.show_info, name='register-list'),
    path('create/', views.create_info, name='register-create'),
    path('register/verify-otp/', views.verify_registration_otp, name='register-verify-otp'),
    path('register/resend-otp/', views.resend_registration_otp, name='register-resend-otp'),
    path('login/', views.login_info, name='login'),
    path('google-login/', views.google_login, name='google-login'),
    path('token/',TokenObtainPairView.as_view()),
    path('refresh/',TokenRefreshView.as_view()),
    path('noteslist/', views.Notelist,name='notelist'),
    path('notes/<int:pk>/open/',views.notes_open,name='notes_open'),
    path('notes/<int:pk>/', views.note_detail, name='note_detail'),
    path('uploadNote/',views.UploadNotes,name='upload notes'),
    path('update/<int:pk>/',views.update_note,name='update'),
    path('delete/<int:pk>/',views.delete_note,name='delete'),
    path('download/<int:pk>/',views.download_note,name='download_note'),
    path('notes/search/',views.search_notes,name='search_notes'),
    path('notes/<int:pk>/like/',views.like_note),
    path('notes/<int:pk>/unlike/',views.unlike_note),
    path('notes/<int:pk>/rate/',views.rate_note),
    path('notes/<int:pk>/rating/',views.note_rating),
    path('notes/<int:pk>/comments/',views.note_comments),
    path('notes/<int:pk>/report/',views.report_note),
    path('comments/<int:pk>/update/',views.update_comment,name='update_comment'),
    path('comments/<int:pk>/delete/',views.delete_comment,name='delete_comment'),
    path('admin/notes/<int:pk>/approve/',views.approve_note,name='approve_note'),
    path('admin/notes/<int:pk>/reject/',views.reject_note,name='reject_note'),
    path('notes/<int:pk>/view/',views.count_note_view,name='count_note_view'),
    path('notes/popular/',views.popular_notes,name='popular_notes'),
    path('notes/most-downloaded/',views.most_downloaded_notes,name='most_downloaded_notes'),
    path('catalog/', views.catalog, name='catalog'),
    path('dashboard/', views.student_dashboard, name='student-dashboard'),


    
]
