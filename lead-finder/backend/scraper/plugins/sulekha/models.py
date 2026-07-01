from dataclasses import dataclass, field


@dataclass
class SuListing:
    name: str = None
    phone: str = None
    address: str = None
    category: str = None
    rating: float = None
    review_count: int = None
    city: str = None
    profile_url: str = None

    def __hash__(self):
        fields = [self.name]
        if self.phone:
            fields.append(f"phone:{self.phone}")
        return hash(tuple(fields))


@dataclass
class SuListingList:
    listings: list = field(default_factory=list)
    _seen: set = field(default_factory=set, init=False)

    def add(self, listing: SuListing):
        h = hash(listing)
        if h not in self._seen:
            self.listings.append(listing)
            self._seen.add(h)

    def __len__(self):
        return len(self.listings)

    def __iter__(self):
        return iter(self.listings)
