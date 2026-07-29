from django.http import JsonResponse


def _json_response(payload, status: int):
    return JsonResponse(payload, status=status, json_dumps_params={"ensure_ascii": False})


def success(data=None, status=200):
    payload = {"success": True, "data": data}
    return _json_response(payload, status=status)


def error(message, status=400):
    payload = {"success": False, "message": message}
    return _json_response(payload, status=status)
