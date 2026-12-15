def absolute_image_url(request, image):
    """URL absoluta de una VehicleImage para og:image (las externas ya lo son)."""
    if not image:
        return ''
    url = image.best_url or ''
    if not url or url.startswith(('http://', 'https://')):
        return url
    return request.build_absolute_uri(url)
