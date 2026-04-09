import json
import random
import re
from urllib.parse import quote
from urllib.request import urlopen

from django.http import JsonResponse
from django.shortcuts import render


LAST_MESSAGE = None


def get_first_message(request):
    return JsonResponse({"message": "Hello there! Ask me for help to see what I can do."})


def get_response(request):
    global LAST_MESSAGE

    message = _extract_message(request)
    normalized = (message or "").strip()

    if not normalized:
        return JsonResponse({"message": "Please send a message."})

    if LAST_MESSAGE is not None and normalized.lower() == LAST_MESSAGE.lower():
        LAST_MESSAGE = normalized
        return JsonResponse({"message": "STOP REPEATING YOURSELF!"})

    LAST_MESSAGE = normalized
    lower_message = normalized.lower()

    if lower_message == "help":
        return JsonResponse(
            {
                "message": (
                    "Commands I know:<br>"
                    "- Gimme image<br>"
                    "- Tell me about &lt;topic&gt;<br>"
                    "- weather in &lt;city&gt;<br>"
                    "- help"
                )
            }
        )

    if lower_message == "gimme image":
        random_id = random.randint(1, 10_000_000)
        img_url = f"https://picsum.photos/300/300?id={random_id}"
        return JsonResponse({"message": f'<img src="{img_url}" alt="Random image" />'})

    wiki_match = re.match(r"tell me about\s+(.+)", normalized, flags=re.IGNORECASE)
    if wiki_match:
        topic = wiki_match.group(1).strip()
        if not topic:
            return JsonResponse({"message": "Tell me what topic you want to learn about."})
        topic_slug = quote(topic.replace(" ", "_"))
        wiki_url = f"https://en.wikipedia.org/wiki/{topic_slug}"
        return JsonResponse(
            {
                "message": f'<a href="{wiki_url}" target="_blank" rel="noopener">Wikipedia article about {topic}</a>'
            }
        )

    weather_match = re.match(r"weather in\s+(.+)", normalized, flags=re.IGNORECASE)
    if weather_match:
        city = weather_match.group(1).strip()
        weather_message = _get_weather_message(city)
        return JsonResponse({"message": weather_message})

    return JsonResponse({"message": "Cannot comprehend."})


def chat_ui(request):
    return render(request, "chatbot/index.html")


def _extract_message(request):
    if request.method == "POST":
        if request.content_type and "application/json" in request.content_type:
            try:
                payload = json.loads(request.body or b"{}")
                return _pick_message_from_payload(payload)
            except json.JSONDecodeError:
                return None
        if request.POST:
            return request.POST.get("message") or request.POST.get("text")

    return (
        request.GET.get("message")
        or request.GET.get("text")
        or request.GET.get("chatMessage")
        or request.GET.get("userMessage")
    )


def _pick_message_from_payload(payload):
    if isinstance(payload, dict):
        for key in ("message", "text", "chatMessage", "userMessage"):
            if payload.get(key):
                return payload.get(key)
    return None


def _get_weather_message(city):
    if not city:
        return "Please provide a city, for example: weather in Pori."

    try:
        geocode_url = (
            "https://geocoding-api.open-meteo.com/v1/search"
            f"?name={quote(city)}&count=1"
        )
        with urlopen(geocode_url, timeout=10) as response:
            geocode_data = json.loads(response.read().decode("utf-8"))

        results = geocode_data.get("results") or []
        if not results:
            return f"I couldn't find weather data for {city}."

        location = results[0]
        latitude = location.get("latitude")
        longitude = location.get("longitude")
        resolved_name = location.get("name") or city

        forecast_url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={latitude}&longitude={longitude}&current=temperature_2m"
        )
        with urlopen(forecast_url, timeout=10) as response:
            forecast_data = json.loads(response.read().decode("utf-8"))

        current = forecast_data.get("current") or {}
        units = forecast_data.get("current_units") or {}
        temperature = current.get("temperature_2m")
        unit = units.get("temperature_2m", "°C")

        if temperature is None:
            return f"I couldn't find current temperature for {resolved_name}."

        return f"Weather in {resolved_name} is currently {temperature}{unit}."
    except Exception:
        return "Weather service is unavailable right now. Please try again later."
