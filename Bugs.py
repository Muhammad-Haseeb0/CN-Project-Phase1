from fastapi import APIRouter, Depends, HTTPException

from Schemas import BugCreate, BugOut, BugStatusUpdate, BugUpdate, Failure, Success


def make_bug_router(*, BugReport, get_db, get_current_user, encrypt_contact, decrypt_contact):
    router = APIRouter(
        prefix="/api/v1",
        responses={401: {"model": Failure}, 403: {"model": Failure}, 404: {"model": Failure}},
    )

    def require_admin(user=Depends(get_current_user)):
        if user.role != "admin":
            raise HTTPException(403, "Admin access required")
        return user

    def get_report(db, bug_id, owner_id=None):
        report = db.get(BugReport, bug_id)
        if report is None:
            raise HTTPException(404, "Bug report not found")
        if owner_id is not None and report.user_id != owner_id:
            raise HTTPException(403, "You can only access your own reports")
        return report

    def to_output(report):
        return BugOut(
            id=report.id,
            user_id=report.user_id,
            title=report.title,
            target=report.target,
            severity=report.severity,
            description=report.description,
            contact_number=decrypt_contact(report.encrypted_contact),
            status=report.status,
            created_at=report.created_at,
        )

    @router.post("/bugs", status_code=201, response_model=Success[BugOut])
    def create_bug(payload: BugCreate, db=Depends(get_db), user=Depends(get_current_user)):
        report = BugReport(
            **payload.model_dump(exclude={"contact_number"}),
            user_id=user.id,
            status="Pending",
            encrypted_contact=encrypt_contact(payload.contact_number),
        )
        db.add(report)
        db.flush()
        output = to_output(report)
        db.commit()
        return Success(data=output)

    @router.get("/bugs", response_model=Success[list[BugOut]])
    def list_own_bugs(db=Depends(get_db), user=Depends(get_current_user)):
        reports = db.query(BugReport).filter_by(user_id=user.id).order_by(BugReport.id).all()
        return Success(data=[to_output(report) for report in reports])

    @router.get("/bugs/{bug_id}", response_model=Success[BugOut])
    def read_bug(bug_id: int, db=Depends(get_db), user=Depends(get_current_user)):
        return Success(data=to_output(get_report(db, bug_id, user.id)))

    @router.patch("/bugs/{bug_id}", response_model=Success[BugOut])
    def update_bug(bug_id: int, payload: BugUpdate, db=Depends(get_db), user=Depends(get_current_user)):
        report = get_report(db, bug_id, user.id)
        changes = payload.model_dump(exclude_unset=True)
        if "contact_number" in changes:
            changes["encrypted_contact"] = encrypt_contact(changes.pop("contact_number"))
        for field, value in changes.items():
            setattr(report, field, value)
        output = to_output(report)
        db.commit()
        return Success(data=output)

    @router.delete("/bugs/{bug_id}", response_model=Success[dict[str, int]])
    def delete_own_bug(bug_id: int, db=Depends(get_db), user=Depends(get_current_user)):
        db.delete(get_report(db, bug_id, user.id))
        db.commit()
        return Success(data={"deleted_id": bug_id})

    @router.get("/admin/bugs", response_model=Success[list[BugOut]])
    def list_all_bugs(db=Depends(get_db), admin=Depends(require_admin)):
        reports = db.query(BugReport).order_by(BugReport.id).all()
        return Success(data=[to_output(report) for report in reports])

    @router.patch("/admin/bugs/{bug_id}/status", response_model=Success[BugOut])
    def update_status(
        bug_id: int, payload: BugStatusUpdate, db=Depends(get_db), admin=Depends(require_admin),
    ):
        report = get_report(db, bug_id)
        report.status = payload.status
        output = to_output(report)
        db.commit()
        return Success(data=output)

    @router.delete("/admin/bugs/{bug_id}", response_model=Success[dict[str, int]])
    def delete_any_bug(bug_id: int, db=Depends(get_db), admin=Depends(require_admin)):
        db.delete(get_report(db, bug_id))
        db.commit()
        return Success(data={"deleted_id": bug_id})

    return router
