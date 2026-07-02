from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import requests

router = APIRouter()


class ReverseGeocodeRequest(BaseModel):
    lat: float
    lng: float


@router.post("/location/reverse")
def reverse_geocode(request: ReverseGeocodeRequest):
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={"lat": request.lat, "lon": request.lng, "format": "json"},
            headers={"User-Agent": "LeadFinder/1.0"},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
    except Exception:
        raise HTTPException(status_code=502, detail="Failed to resolve location")

    address = data.get("address", {})
    city = (
        address.get("city")
        or address.get("town")
        or address.get("village")
        or address.get("suburb")
        or address.get("county")
    )
    pincode = address.get("postcode")

    return {
        "pincode": pincode,
        "city": city,
        "display_name": data.get("display_name"),
    }
