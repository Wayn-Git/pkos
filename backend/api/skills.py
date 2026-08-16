"""Skills registry API endpoints."""
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.db import get_db, SkillModel

router = APIRouter()


class SkillCreateRequest(BaseModel):
    id: Optional[str] = None
    name: str
    description: str = ""
    prompt: str = ""
    author: str = "User"
    enabled: bool = True


@router.get("/skills")
def list_skills():
    """List all configured skills."""
    db = get_db()
    return db.get_skills()


@router.post("/skills")
def create_or_update_skill(req: SkillCreateRequest):
    """Create or update a skill."""
    db = get_db()
    skill = SkillModel(
        id=req.id or req.name.lower().replace(" ", "-"),
        name=req.name,
        description=req.description,
        prompt=req.prompt,
        author=req.author,
        enabled=req.enabled
    )
    return db.save_skill(skill)


@router.post("/skills/{skill_id}/toggle")
def toggle_skill(skill_id: str):
    """Toggle a skill on/off."""
    db = get_db()
    skills = db.get_skills()
    target = next((s for s in skills if s.id == skill_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Skill not found")
    target.enabled = not target.enabled
    return db.save_skill(target)


@router.delete("/skills/{skill_id}")
def delete_skill(skill_id: str):
    """Delete a skill."""
    db = get_db()
    success = db.delete_skill(skill_id)
    if not success:
        raise HTTPException(status_code=404, detail="Skill not found")
    return {"status": "deleted", "id": skill_id}
