from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

from ...models import User
from .. import manual
from ..deps import current_user, render

router = APIRouter()


@router.get("/manual")
def manual_page(request: Request, book: str = "", q: str = "", tab: str = "", user: User = Depends(current_user)):
    if tab and not book and not q:  # links from the first version of the manual (?tab=<chapter>)
        return RedirectResponse(f"/manual?book=user#part-{tab}", status_code=301)
    books = manual.books()
    current = manual.book(book) or (books[0] if books else None)
    query = q.strip()
    return render(request, "manual.html", {
        "books": books, "book": current, "q": query,
        "book_items": [(b.id, b.title) for b in books],
        "results": manual.search(query) if query else None,
    })
