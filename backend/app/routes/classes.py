"""Classes: a teacher shares a code, students join, and the teacher sees shared mistakes."""

import secrets
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.auth import AuthUser, get_current_user
from app.mathcore.classroom import summarise
from app.models import ClassCreate, ClassJoin
from app.services.supabase_client import get_supabase

router = APIRouter(prefix="/classes", tags=["classes"])

CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I/L


@router.post("", status_code=201)
def create_class(payload: ClassCreate, user: Annotated[AuthUser, Depends(get_current_user)]) -> dict:
    code = "".join(secrets.choice(CODE_LETTERS) for _ in range(8))
    row = {"teacher_id": user.user_id, "name": payload.name.strip(), "join_code": code}
    created = get_supabase().table("classes").insert(row).execute().data[0]
    return {"id": created["id"], "name": created["name"], "join_code": created["join_code"]}


@router.get("")
def my_classes(user: Annotated[AuthUser, Depends(get_current_user)]) -> list[dict]:
    result = (get_supabase().table("classes").select("id, name, join_code")
              .eq("teacher_id", user.user_id).order("created_at", desc=True).execute())
    return result.data or []


@router.post("/join")
def join_class(payload: ClassJoin, user: Annotated[AuthUser, Depends(get_current_user)]) -> dict:
    supabase = get_supabase()
    found = supabase.table("classes").select("id, name").eq("join_code", payload.code.strip().upper()).execute().data
    if not found:
        raise HTTPException(status_code=404, detail="No class has that code")
    supabase.table("class_members").upsert({
        "class_id": found[0]["id"], "student_id": user.user_id, "display_name": payload.display_name.strip(),
    }).execute()
    return {"name": found[0]["name"]}


@router.get("/{class_id}")
def class_summary(class_id: UUID, user: Annotated[AuthUser, Depends(get_current_user)]) -> dict:
    supabase = get_supabase()
    # The teacher_id filter is the access check: other people's classes read as missing.
    owned = (supabase.table("classes").select("id, name, join_code")
             .eq("id", str(class_id)).eq("teacher_id", user.user_id).execute().data)
    if not owned:
        raise HTTPException(status_code=404, detail="Class not found")
    members = (supabase.table("class_members").select("student_id, display_name, joined_at")
               .eq("class_id", str(class_id)).execute().data or [])
    names = {m["student_id"]: m["display_name"] for m in members}
    joined = {m["student_id"]: m["joined_at"] for m in members}
    attempts = []
    if names:
        attempts = (supabase.table("attempts").select("*").in_("student_id", list(names))
                    .order("created_at", desc=True).limit(1000).execute().data or [])
        # Work done before joining stays private to the student.
        attempts = [a for a in attempts if a["created_at"] >= joined[a["student_id"]]]
    return {**summarise(attempts, names), "name": owned[0]["name"], "join_code": owned[0]["join_code"], "sample": False}
