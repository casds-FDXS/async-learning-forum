from django.urls import path

from . import views


urlpatterns = [
    path("", views.api_index),
    path("ping", views.ping),
    path("boards", views.get_boards_view),
    path("posts/latest", views.get_latest_posts_view),
    path("boards/<int:board_id>/posts", views.get_posts_by_board_view),
    path("posts/<int:post_id>", views.get_post_detail_view),
    path("posts", views.create_post_view),
    path("posts/<int:post_id>/comments", views.create_comment_view),
    path("ai/generate", views.generate_ai_view),
    path("ai/preview", views.preview_ai_view),
    path("admin/overview", views.admin_overview_view),
    path("admin/users", views.admin_users_view),
    path("admin/records", views.admin_records_view),
    path("admin/users/block", views.admin_block_user_view),
    path("admin/posts/<int:post_id>/hide", views.admin_hide_post_view),
    path("admin/comments/<int:comment_id>/hide", views.admin_hide_comment_view),
]
