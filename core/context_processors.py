def user_role(request):
    if request.user.is_authenticated:
        try:
            role = request.user.profile.role
        except Exception:
            role = 'customer'
        return {'user_role': role}
    return {'user_role': None}
