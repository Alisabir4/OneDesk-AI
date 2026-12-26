# Local service discovery

Use **Find Nearby** or ask the AI Assistant for a provider. Combined search
queries OpenStreetMap and available live directories, plus Google Places when
configured. Follow-ups reuse the previous location.

## Sources and coverage

- OpenStreetMap uses the public Overpass API. Search terms include language
  course variants, and results require matching tags or text. Public Overpass
  may be slow or unavailable. The map shows only OpenStreetMap coordinates.
- The British Council Pakistan registration directory is read live for IELTS
  registration centres. Registration does not establish that a centre runs
  classes or administers tests.
- Selected provider and institutional pages are checked live for additional
  Pakistan listings. This curated coverage is limited to the places and
  services in `onedesk/directories.py`. A failed source or missing evidence
  does not produce a listing.
- Google Places is optional. Set `GOOGLE_PLACES_API_KEY` in the environment
  or Streamlit Secrets and enable Places API (New) and billing. Searches may
  make multiple billable requests. Restrict the key and set quotas. Google
  results link to Google Maps and are kept in the current session only.

Combined search prioritizes the requested city, then results within 15 km,
then the selected wider radius. If fewer than three results are found and
OpenStreetMap is available, it attempts a nearby city within 60 km. City
boundaries can be unconfirmed for map records without a city tag. Listings
label the source and location, and branches are retained separately when
their addresses differ.

Contacts and course information come from the linked source. They may be
outdated. No rating, price, accreditation or current availability is inferred.
Budget is captured but cannot be enforced without reliable prices. Google
ratings are shown only when returned. Groq may select evidence-based reason
codes using listing names, which are sent to Groq when configured.

## Live checks

Run `python scripts/check_discovery_live.py --source combined` to query real
sources. Use `--source osm`, `directory` or `google` for separate checks.
The Google check reports NOT CONFIGURED when no key is available. These checks
require network access and Google requests may incur charges.

References

- https://wiki.openstreetmap.org/wiki/Overpass_API
- https://www.openstreetmap.org/copyright
- https://developers.google.com/maps/documentation/places/web-service/text-search
- https://developers.google.com/maps/documentation/places/web-service/usage-and-billing
