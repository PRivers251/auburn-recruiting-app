from dataclasses import dataclass, field


@dataclass
class Prediction:
    team: str
    percent: float


@dataclass
class Player:
    key: int = 0
    name: str = ""
    currentTeam: str = ""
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
    predictions: list[Prediction] = field(default_factory=list)

    @classmethod
    def from_on3(cls, data: dict) -> "Player":
        status = data.get("commitStatus") or {}
        rating = data.get("transferRating") or {}
        committed_org = status.get("committedOrganization") or {}

        return cls(
            key=data.get("key") or 0,
            name=data.get("name") or "",
            currentTeam=(data.get("lastTeam") or {}).get("fullName") or "",
            position=data.get("positionAbbreviation") or "",
            classYear=str(data.get("classYear") or ""),
            height=data.get("height") or "",
            weight=data.get("weight") or 0,
            starRating=rating.get("consensusStars") or -1,
            rating=rating.get("consensusRating") or -1,
            positionRanking=rating.get("consensusPositionRank") or rating.get("positionRank") or -1,
            commitStatus=status.get("type") or "",
            committedTo=committed_org.get("fullName") or "",
            enteredDate=status.get("transferEntered") or "",
            imageUrl=data.get("defaultAssetUrl") or "",
            predictions=[
                Prediction(
                    team=(p.get("organization") or {}).get("fullName") or "",
                    percent=round(p.get("percent") or 0, 1),
                )
                for p in data.get("predictions") or []
            ],
        )
