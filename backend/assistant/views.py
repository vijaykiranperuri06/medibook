import logging

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import engine, i18n, llm
from . import knowledge as K

logger = logging.getLogger(__name__)
MAX_IMAGE_CHARS = 7_000_000  # ~5 MB image as base64


class AssistantConfigView(APIView):
    """GET /api/assistant/config/ -> name, mode (ai|basic) and starter suggestions."""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        return Response(
            {
                "name": K.ASSISTANT_NAME,
                "mode": "ai" if llm.is_enabled() else "basic",
                "languages": i18n.LANGUAGES,
                "quick_replies": K.QUICK_REPLIES_DEFAULT,
                "disclaimer": i18n.S("en")["disclaimer"],
                "i18n": {
                    code: {"quick_replies": i18n.S(code)["quick_default"], "disclaimer": i18n.S(code)["disclaimer"]}
                    for code in i18n.LANGUAGES
                },
            }
        )


class AssistantChatView(APIView):
    """
    POST /api/assistant/chat/
    {message, history: [{role, content}], image?: dataURL, attachment_text?: str,
     use_last_prescription?: bool, lang?: "auto"|"en"|"hi"|"te"}
    """

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "assistant"

    def post(self, request):
        message = str(request.data.get("message", ""))[:2000]
        history = request.data.get("history") or []
        image = request.data.get("image") or None
        attachment_text = str(request.data.get("attachment_text", ""))[:8000]
        use_last = bool(request.data.get("use_last_prescription"))
        user = request.user if request.user.is_authenticated else None
        requested = request.data.get("lang", "auto")
        requested = requested if requested in ("auto", "en", "hi", "te") else "auto"
        lang = i18n.detect_language(message, requested)

        if not isinstance(history, list):
            history = []
        if image and len(image) > MAX_IMAGE_CHARS:
            return Response({"detail": "That image is too large. Please attach one under 5 MB."}, status=status.HTTP_400_BAD_REQUEST)
        if not (message.strip() or image or attachment_text or use_last):
            return Response({"detail": "Type a message or attach a prescription."}, status=status.HTTP_400_BAD_REQUEST)

        # Safety checks always run on the deterministic engine first (in every language)
        if engine.is_emergency(message):
            result = engine.respond(user, message, lang=lang)
            result["mode"] = "safety"
            return Response(result)

        if llm.is_enabled() and not use_last:
            try:
                result = llm.respond(user, message, history=history, image=image, attachment_text=attachment_text, lang=lang)
                result["mode"] = "ai"
                return Response(result)
            except llm.LLMError as exc:
                logger.warning("Assistant AI mode failed, using basic mode: %s", exc)

        if image and not attachment_text:
            result = engine.new_response(i18n.S(lang)["image_basic"], lang)
        else:
            result = engine.respond(user, message, attachment_text=attachment_text, use_last_prescription=use_last, lang=lang)
        result["mode"] = "basic"
        return Response(result)
