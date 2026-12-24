class ApiError(Exception):
    def __init__(self, status, message, error="critical"):
        self.status = status
        self.body = {"error": error, "code": status, "message": message}
        super().__init__(status)


def field(name, message, code="invalid"):
    return {"path": name, "message": message, "code": str(code)}


def invalid(errors):
    return ApiError(400, errors, "validation unsuccessful")


def forbidden():
    return ApiError(403, "No API token provided or is not valid", "Необходимо авторизоваться")


def not_found():
    return ApiError(404, "Такого поста не существует")
