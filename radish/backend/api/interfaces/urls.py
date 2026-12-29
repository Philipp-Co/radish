from django.urls import path

from api.interfaces.admin.views import (
    admin_chat_views,
    admin_effect_views,
    admin_map_views,
    admin_sprite_views,
    admin_terrain_views,
    admin_views,
    admin_wanted_views,
)
from api.interfaces.armies.views import catalog_views
from api.interfaces.datenschutz.views import admin_views as admin_datenschutz_views
from api.interfaces.datenschutz.views import public_views as public_datenschutz_views
from api.interfaces.forum.views import admin_views as admin_forum_views
from api.interfaces.forum.views import attachment_views, post_views, rule_views, thread_views, topic_views
from api.interfaces.fraktionen.views import admin_views as admin_fraktionen_views
from api.interfaces.fraktionen.views import faction_views, image_views
from api.interfaces.impressum.views import admin_views as admin_impressum_views
from api.interfaces.impressum.views import public_views as public_impressum_views
from api.interfaces.lizenzen.views import admin_views as admin_lizenzen_views
from api.interfaces.lizenzen.views import public_views as public_lizenzen_views
from api.interfaces.news.views import admin_views as admin_news_views
from api.interfaces.news.views import public_views as public_news_views
from api.interfaces.player.views import army_views, client_views, lobby_views, map_views
from api.interfaces.public.views import wanted_views
from api.interfaces.servers.views import server_views
from api.interfaces.social.views import chat_views, friend_views, ignore_views, invitation_views, search_views
from api.models import EntityProfile, Equipment, Species, UnitType, Weapon

app_name = "api"

urlpatterns = [
    path("servers/", server_views.ServerView.as_view(), name="server-register"),
    path(
        "servers/<str:name>/",
        server_views.ServerView.as_view(),
        name="server-unregister",
    ),
    path(
        "servers/<str:name>/game-finished/",
        server_views.GameFinishedView.as_view(),
        name="server-game-finished",
    ),
    path("client/game/", client_views.GameCreateView.as_view(), name="client-game-create"),
    path("client/game/start/", client_views.GameStartView.as_view(), name="client-game-start"),
    path("client/game/join/", client_views.GameJoinView.as_view(), name="client-game-join"),
    path("client/game/army/", lobby_views.GameArmyView.as_view(), name="client-game-army"),
    path("client/game/points/", lobby_views.GamePointsView.as_view(), name="client-game-points"),
    path("client/game/current/", client_views.CurrentGameView.as_view(), name="client-game-current"),
    path("client/game/leave/", client_views.LeaveGameView.as_view(), name="client-game-leave"),
    path("client/games/", client_views.GameListView.as_view(), name="client-game-list"),
    path("client/players/", search_views.PlayerSearchView.as_view(), name="client-player-search"),
    path("client/friends/", friend_views.FriendListView.as_view(), name="client-friend-list"),
    path("client/friends/<str:identifier>/", friend_views.FriendView.as_view(), name="client-friend"),
    path("client/ignored/<str:identifier>/", ignore_views.IgnoreView.as_view(), name="client-ignored"),
    path("client/chats/", chat_views.ChatListView.as_view(), name="client-chat-list"),
    path("client/chats/<str:identifier>/", chat_views.ChatView.as_view(), name="client-chat"),
    path(
        "client/chats/<str:identifier>/received/", chat_views.ChatReceivedView.as_view(), name="client-chat-received"
    ),
    path("client/invitations/", invitation_views.InvitationListView.as_view(), name="client-invitation-list"),
    path("client/invitations/<str:identifier>/", invitation_views.InvitationView.as_view(), name="client-invitation"),
    path(
        "client/invitations/<str:identifier>/accept/",
        invitation_views.InvitationAcceptView.as_view(),
        name="client-invitation-accept",
    ),
    path("client/catalog/", army_views.CatalogView.as_view(), name="client-catalog"),
    path("client/maps/", map_views.MapListView.as_view(), name="client-map-list"),
    path("client/maps/<str:name>/", map_views.MapDetailView.as_view(), name="client-map-detail"),
    path("client/armies/", army_views.ArmyListView.as_view(), name="client-army-list"),
    path(
        "client/armies/<int:army_id>/",
        army_views.ArmyDetailView.as_view(),
        name="client-army-detail",
    ),
    path(
        "armies/admin/catalog/species/",
        catalog_views.AdminSpeciesListView.as_view(),
        name="armies-admin-catalog-species-list",
    ),
    path(
        "armies/admin/catalog/species/<int:pk>/",
        catalog_views.AdminSpeciesDetailView.as_view(),
        name="armies-admin-catalog-species-detail",
    ),
    path(
        "armies/admin/catalog/species/<int:pk>/removal-impact/",
        catalog_views.AdminRemovalImpactView.as_view(model=Species),
        name="armies-admin-catalog-species-removal-impact",
    ),
    path(
        "armies/admin/catalog/unit-types/",
        catalog_views.AdminUnitTypeListView.as_view(),
        name="armies-admin-catalog-unit-type-list",
    ),
    path(
        "armies/admin/catalog/unit-types/<int:pk>/",
        catalog_views.AdminUnitTypeDetailView.as_view(),
        name="armies-admin-catalog-unit-type-detail",
    ),
    path(
        "armies/admin/catalog/unit-types/<int:pk>/removal-impact/",
        catalog_views.AdminRemovalImpactView.as_view(model=UnitType),
        name="armies-admin-catalog-unit-type-removal-impact",
    ),
    path(
        "armies/admin/catalog/profiles/",
        catalog_views.AdminEntityProfileListView.as_view(),
        name="armies-admin-catalog-profile-list",
    ),
    path(
        "armies/admin/catalog/profiles/<int:pk>/",
        catalog_views.AdminEntityProfileDetailView.as_view(),
        name="armies-admin-catalog-profile-detail",
    ),
    path(
        "armies/admin/catalog/profiles/<int:pk>/removal-impact/",
        catalog_views.AdminRemovalImpactView.as_view(model=EntityProfile),
        name="armies-admin-catalog-profile-removal-impact",
    ),
    path(
        "armies/admin/catalog/weapons/",
        catalog_views.AdminWeaponListView.as_view(),
        name="armies-admin-catalog-weapon-list",
    ),
    path(
        "armies/admin/catalog/weapons/<int:pk>/",
        catalog_views.AdminWeaponDetailView.as_view(),
        name="armies-admin-catalog-weapon-detail",
    ),
    path(
        "armies/admin/catalog/weapons/<int:pk>/removal-impact/",
        catalog_views.AdminRemovalImpactView.as_view(model=Weapon),
        name="armies-admin-catalog-weapon-removal-impact",
    ),
    path(
        "armies/admin/catalog/equipment/",
        catalog_views.AdminEquipmentListView.as_view(),
        name="armies-admin-catalog-equipment-list",
    ),
    path(
        "armies/admin/catalog/equipment/<int:pk>/",
        catalog_views.AdminEquipmentDetailView.as_view(),
        name="armies-admin-catalog-equipment-detail",
    ),
    path(
        "armies/admin/catalog/equipment/<int:pk>/removal-impact/",
        catalog_views.AdminRemovalImpactView.as_view(model=Equipment),
        name="armies-admin-catalog-equipment-removal-impact",
    ),
    path("forum/topics/", topic_views.TopicListView.as_view(), name="forum-topic-list"),
    path("forum/topics/<int:topic_id>/", topic_views.TopicView.as_view(), name="forum-topic"),
    path("forum/topics/<int:topic_id>/threads/", thread_views.ThreadListView.as_view(), name="forum-thread-list"),
    path("forum/threads/newest/", thread_views.NewestThreadsView.as_view(), name="forum-newest-threads"),
    path("forum/threads/<int:thread_id>/", thread_views.ThreadView.as_view(), name="forum-thread"),
    path("forum/threads/<int:thread_id>/posts/", post_views.PostListView.as_view(), name="forum-post-list"),
    path("forum/posts/<int:post_id>/", post_views.PostView.as_view(), name="forum-post"),
    path(
        "forum/posts/<int:post_id>/attachments/",
        attachment_views.AttachmentListView.as_view(),
        name="forum-attachment-list",
    ),
    path("forum/attachments/<uuid:attachment_id>/", attachment_views.AttachmentView.as_view(), name="forum-attachment"),
    path("forum/rules/", rule_views.RuleListView.as_view(), name="forum-rule-list"),
    path("forum/rules/intro/", rule_views.RulesIntroView.as_view(), name="forum-rules-intro"),
    path("forum/consequences/", rule_views.ConsequenceListView.as_view(), name="forum-consequence-list"),
    path("forum/admin/topics/", admin_forum_views.AdminTopicListView.as_view(), name="forum-admin-topic-list"),
    path("forum/admin/topics/<int:topic_id>/", admin_forum_views.AdminTopicView.as_view(), name="forum-admin-topic"),
    path("forum/admin/rules/", admin_forum_views.AdminRuleListView.as_view(), name="forum-admin-rule-list"),
    path("forum/admin/rules/<int:entry_id>/", admin_forum_views.AdminRuleView.as_view(), name="forum-admin-rule"),
    path("forum/admin/rules/intro/", admin_forum_views.AdminRulesIntroView.as_view(), name="forum-admin-rules-intro"),
    path(
        "forum/admin/consequences/",
        admin_forum_views.AdminConsequenceListView.as_view(),
        name="forum-admin-consequence-list",
    ),
    path(
        "forum/admin/consequences/<int:entry_id>/",
        admin_forum_views.AdminConsequenceView.as_view(),
        name="forum-admin-consequence",
    ),
    path(
        "forum/admin/threads/<int:thread_id>/",
        admin_forum_views.AdminThreadView.as_view(),
        name="forum-admin-thread",
    ),
    path(
        "forum/admin/threads/<int:thread_id>/closed/",
        admin_forum_views.AdminThreadClosedView.as_view(),
        name="forum-admin-thread-closed",
    ),
    path(
        "forum/admin/threads/<int:thread_id>/topic/",
        admin_forum_views.AdminThreadTopicView.as_view(),
        name="forum-admin-thread-topic",
    ),
    path("forum/admin/posts/<int:post_id>/", admin_forum_views.AdminPostView.as_view(), name="forum-admin-post"),
    path("fraktionen/factions/", faction_views.FactionListView.as_view(), name="fraktionen-faction-list"),
    # path statt str: der Name einer Fraktion darf einen Schraegstrich enthalten.
    path("fraktionen/factions/<path:name>/", faction_views.FactionView.as_view(), name="fraktionen-faction"),
    path("fraktionen/images/<uuid:image_id>/", image_views.ImageView.as_view(), name="fraktionen-image"),
    path(
        "fraktionen/admin/articles/",
        admin_fraktionen_views.AdminArticleListView.as_view(),
        name="fraktionen-admin-article-list",
    ),
    path(
        "fraktionen/admin/articles/<int:article_id>/",
        admin_fraktionen_views.AdminArticleView.as_view(),
        name="fraktionen-admin-article",
    ),
    path(
        "fraktionen/admin/articles/<int:article_id>/image/",
        admin_fraktionen_views.AdminArticleImageView.as_view(),
        name="fraktionen-admin-article-image",
    ),
    path("public/wanted/", wanted_views.WantedPostListView.as_view(), name="public-wanted-list"),
    path("public/news/", public_news_views.NewsListView.as_view(), name="public-news-list"),
    path("public/impressum/", public_impressum_views.ImpressumView.as_view(), name="public-impressum"),
    path("public/datenschutz/", public_datenschutz_views.DatenschutzView.as_view(), name="public-datenschutz"),
    path("public/lizenzen/", public_lizenzen_views.LicenseListView.as_view(), name="public-lizenzen-list"),
    path("admin/chats/", admin_chat_views.AdminChatView.as_view(), name="admin-chats"),
    path("admin/wanted/", admin_wanted_views.AdminWantedPostListView.as_view(), name="admin-wanted-list"),
    path(
        "admin/wanted/<int:post_id>/",
        admin_wanted_views.AdminWantedPostDetailView.as_view(),
        name="admin-wanted-detail",
    ),
    path("admin/news/", admin_news_views.AdminNewsListView.as_view(), name="admin-news-list"),
    path("admin/news/<int:entry_id>/", admin_news_views.AdminNewsDetailView.as_view(), name="admin-news-detail"),
    path("admin/impressum/", admin_impressum_views.AdminImpressumView.as_view(), name="admin-impressum"),
    path("admin/datenschutz/", admin_datenschutz_views.AdminDatenschutzView.as_view(), name="admin-datenschutz"),
    path("admin/lizenzen/", admin_lizenzen_views.AdminLicenseListView.as_view(), name="admin-lizenzen-list"),
    path(
        "admin/lizenzen/<int:license_id>/",
        admin_lizenzen_views.AdminLicenseDetailView.as_view(),
        name="admin-lizenzen-detail",
    ),
    path("admin/servers/", admin_views.AdminServerListView.as_view(), name="admin-server-list"),
    path("admin/sprites/", admin_sprite_views.AdminSpriteListView.as_view(), name="admin-sprite-list"),
    path(
        "admin/sprites/<int:pk>/",
        admin_sprite_views.AdminSpriteDetailView.as_view(),
        name="admin-sprite-detail",
    ),
    path(
        "admin/sprites/<int:sprite_id>/images/",
        admin_sprite_views.AdminSpriteImageListView.as_view(),
        name="admin-sprite-image-list",
    ),
    path(
        "admin/sprites/<int:sprite_id>/images/<int:image_id>/",
        admin_sprite_views.AdminSpriteImageDetailView.as_view(),
        name="admin-sprite-image-detail",
    ),
    path(
        "admin/sprites/<int:sprite_id>/images/<int:image_id>/file/",
        admin_sprite_views.AdminSpriteImageFileView.as_view(),
        name="admin-sprite-image-file",
    ),
    path(
        "admin/sprites/<int:sprite_id>/atlases/",
        admin_sprite_views.AdminSpriteAtlasesView.as_view(),
        name="admin-sprite-atlases",
    ),
    path(
        "admin/terrain/",
        admin_views.AdminTerrainTypeListView.as_view(),
        name="admin-terrain-list",
    ),
    path(
        "admin/terrain/<str:code>/",
        admin_views.AdminTerrainTypeDetailView.as_view(),
        name="admin-terrain-detail",
    ),
    path(
        "admin/terrain/<str:code>/images/",
        admin_terrain_views.AdminTerrainImageListView.as_view(),
        name="admin-terrain-image-list",
    ),
    path(
        "admin/terrain/<str:code>/images/<int:image_id>/",
        admin_terrain_views.AdminTerrainImageDetailView.as_view(),
        name="admin-terrain-image-detail",
    ),
    path(
        "admin/terrain/<str:code>/images/<int:image_id>/file/",
        admin_terrain_views.AdminTerrainImageFileView.as_view(),
        name="admin-terrain-image-file",
    ),
    path(
        "admin/terrain/<str:code>/look/",
        admin_terrain_views.AdminTerrainLookView.as_view(),
        name="admin-terrain-look",
    ),
    path("admin/effects/", admin_effect_views.AdminEffectListView.as_view(), name="admin-effect-list"),
    path(
        "admin/effects/<int:pk>/",
        admin_effect_views.AdminEffectDetailView.as_view(),
        name="admin-effect-detail",
    ),
    path(
        "admin/effects/<int:effect_id>/images/",
        admin_effect_views.AdminEffectImageListView.as_view(),
        name="admin-effect-image-list",
    ),
    path(
        "admin/effects/<int:effect_id>/images/<int:image_id>/",
        admin_effect_views.AdminEffectImageDetailView.as_view(),
        name="admin-effect-image-detail",
    ),
    path(
        "admin/effects/<int:effect_id>/images/<int:image_id>/file/",
        admin_effect_views.AdminEffectImageFileView.as_view(),
        name="admin-effect-image-file",
    ),
    path(
        "admin/effects/<int:effect_id>/atlases/",
        admin_effect_views.AdminEffectAtlasesView.as_view(),
        name="admin-effect-atlases",
    ),
    path("admin/maps/", admin_map_views.AdminMapListView.as_view(), name="admin-map-list"),
    path("admin/maps/<str:name>/", admin_map_views.AdminMapDetailView.as_view(), name="admin-map-detail"),
]
