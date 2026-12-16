"""HTTP routes for the school attendance API."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .repository import SchoolRepository
from .schemas import AttendanceRead, SchoolCreate, SchoolRead, StudentCreate, StudentRead
from .services import SchoolNotFound, SchoolService

router = APIRouter(tags=["Écoles"])


def get_repository(request: Request) -> SchoolRepository:
    return request.app.state.repository


def get_service(repository: SchoolRepository = Depends(get_repository)) -> SchoolService:
    return SchoolService(repository)


def not_found():
    raise HTTPException(status_code=404, detail="École introuvable")


@router.post("/school", response_model=SchoolRead, status_code=201, summary="Créer une école")
def create_school(data: SchoolCreate, response: Response, service: SchoolService = Depends(get_service)):
    school = service.create_school(data.name)
    response.headers["Location"] = f"/school/{school['id']}"
    return school


@router.get("/school/{school_id}", response_model=SchoolRead, summary="Consulter une école")
def get_school(school_id: int, service: SchoolService = Depends(get_service)):
    try:
        return service.get_school(school_id)
    except SchoolNotFound:
        not_found()


@router.post(
    "/school/{school_id}/student",
    response_model=StudentRead,
    status_code=201,
    summary="Ajouter un étudiant avec son horaire hebdomadaire",
)
def create_student(school_id: int, data: StudentCreate, service: SchoolService = Depends(get_service)):
    try:
        return service.create_student(school_id, data)
    except SchoolNotFound:
        not_found()


@router.get("/school/{school_id}/in", response_model=AttendanceRead, summary="Lister les étudiants présents")
def students_in(school_id: int, service: SchoolService = Depends(get_service)):
    try:
        return service.attendance(school_id, "in")
    except SchoolNotFound:
        not_found()


@router.get("/school/{school_id}/out", response_model=AttendanceRead, summary="Lister les étudiants absents")
def students_out(school_id: int, service: SchoolService = Depends(get_service)):
    try:
        return service.attendance(school_id, "out")
    except SchoolNotFound:
        not_found()
