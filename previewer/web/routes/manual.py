from fastapi import APIRouter, Depends, Request

from ...models import User
from .. import manual
from ..deps import current_user, render

router = APIRouter()


@router.get("/manual")
def manual_page(request: Request, tab: str = "", q: str = "", user: User = Depends(current_user)):
    chapters = manual.chapters()
    current = manual.chapter(tab) or (chapters[0] if chapters else None)
    return render(request, "manual.html", {
        "chapters": chapters, "chapter": current, "q": q.strip(),
        "tab_items": [(c.slug, c.title) for c in chapters],
        "results": manual.search(q) if q.strip() else None,
    })
