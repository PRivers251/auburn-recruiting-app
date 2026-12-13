from dataclasses import dataclass, field

TEAM = "Auburn Tigers"


@dataclass
class Prediction:
    team: str
    percent: float


@dataclass
class Player:
    key: int = 0
    name: str = ""
    currentTeam: str = ""
    highSchool: str = ""
    hometown: str = ""
    position: str = ""
    classYear: str = ""
    height: str = ""
    weight: int = 0
    starRating: int = -1
    rating: float = -1
    positionRanking: int = -1
    commitStatus: str = ""
    committedTo: str = ""
    enteredDate: str = ""
    imageUrl: str = ""
    auburnPercent: float = 0
    predictions: list[Prediction] = field(default_factory=list)

    @classmethod
    def from_on3(cls, data: dict) -> "Player":
        status = data.get("commitStatus") or {}
        committed_org = status.get("committedOrganization") or {}
        # Transfer records carry a transferRating (null if unrated); don't fall back to
        # their old high school rating. High school records only have "rating".
        rating = (data.get("transferRating") if "transferRating" in data else data.get("rating")) or {}

        predictions = [
            Prediction(
                team=(p.get("organization") or {}).get("fullName") or "",
                percent=round(p.get("percent") or 0, 1),
            )
            for p in data.get("predictions") or []
        ]

        return cls(
            key=data.get("key") or 0,
            name=data.get("name") or "",
            currentTeam=(data.get("lastTeam") or {}).get("fullName") or "",
            highSchool=data.get("highSchoolName") or "",
            hometown=(data.get("homeTownName") or "").strip("()"),
            position=data.get("positionAbbreviation") or "",
            classYear=str(data.get("classYear") or ""),
            height=data.get("height") or "",
            weight=data.get("weight") or 0,
            starRating=rating.get("consensusStars") or rating.get("stars") or -1,
            rating=rating.get("consensusRating") or rating.get("rating") or -1,
            positionRanking=rating.get("consensusPositionRank") or rating.get("positionRank") or -1,
            commitStatus=status.get("type") or "",
            committedTo=committed_org.get("fullName") or "",
            enteredDate=status.get("transferEntered") or "",
            imageUrl=data.get("defaultAssetUrl") or "",
            auburnPercent=max((p.percent for p in predictions if p.team == TEAM), default=0),
            predictions=predictions,
        )


@dataclass
class Visit:
    date: str = ""          # ISO date, e.g. 2026-11-21
    upcoming: bool = False
    official: bool = False
    player: Player = field(default_factory=Player)

    @classmethod
    def from_on3(cls, data: dict, date: str, upcoming: bool) -> "Visit":
        """Build from one entry of On3's team visits page (a different shape than the API lists)."""
        info = data.get("player") or {}
        status = data.get("status") or {}
        rating = data.get("rating") or {}
        asset = info.get("defaultAsset") or {}

        predictions = [
            Prediction(
                team=(p.get("organization") or {}).get("fullName") or "",
                percent=round(p.get("percent") or 0, 1),
            )
            for p in data.get("rpm") or []
            if p.get("showRpmPercentage", True)
        ]

        player = Player(
            key=info.get("key") or 0,
            name=info.get("fullName") or "",
            highSchool=info.get("highSchoolName") or "",
            hometown=(info.get("hometown") or {}).get("abbr") or "",
            position=(info.get("position") or {}).get("abbr") or "",
            classYear=str(info.get("classYear") or ""),
            height=info.get("height") or "",
            weight=info.get("weight") or 0,
            starRating=rating.get("consensusStars") or rating.get("stars") or -1,
            rating=rating.get("consensusRating") or rating.get("rating") or -1,
            positionRanking=rating.get("consensusPositionRank") or rating.get("positionRank") or -1,
            commitStatus="" if status.get("type") in (None, "None") else status["type"],
            committedTo=(status.get("committedAsset") or {}).get("fullName") or "",
            imageUrl=f"https://{asset['domain']}{asset['source']}" if asset.get("domain") and asset.get("source") else "",
            auburnPercent=max((p.percent for p in predictions if p.team == TEAM), default=0),
            predictions=predictions,
        )
        return cls(date=date, upcoming=upcoming, official=bool(data.get("official")), player=player)
