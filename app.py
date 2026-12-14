"""Streamlit interface for finding, inspecting and comparing songs by lyric terms."""

from difflib import get_close_matches

import pandas as pd
import streamlit as st

from fetch_data import DATA, FILES
from load_data import load_catalog
from search import InvertedIndex, Results


@st.cache_resource(show_spinner="Reading the song catalog and building the index…", max_entries=1)
def open_index(version: tuple) -> InvertedIndex:
    """Reuse an immutable search corpus until any of the three data files changes."""
    return InvertedIndex(load_catalog())


def ranked_tracks(results: Results):
    """Let the listener restrict the ranking to one annotated genre."""
    genre = st.selectbox("Filter ranking by genre", ["All genres", *sorted(results.catalog.genres)])
    hits = results.top(10, None if genre == "All genres" else genre)
    if not hits:
        st.info("No matches in this genre. Choose All genres or try another word.")
        return
    rows = []
    for position, hit in enumerate(hits, 1):
        rows.append({
            "Rank": position,
            "Title": hit.track.title,
            "Artist": hit.track.artist,
            "Genre": hit.track.genre or "Unlabeled",
            "Matched words": ", ".join(word for word, _ in hit.components),
            "Score": hit.score,
        })
    st.dataframe(rows, hide_index=True, width="stretch", height="content", column_config={
        "Score": st.column_config.NumberColumn(format="%.3f"),
    })
    st.caption("Scores add the TF-IDF weights of the matching words. Equal scores sort by MSD track ID.")


def inspect_track(results: Results, index: InvertedIndex):
    """Explain a selected result with exact counts and corpus frequencies."""
    hits = results.top(10)
    selected = st.selectbox(
        "Inspect a track from the overall top 10", range(len(hits)),
        format_func=lambda i: f"{i + 1}. {hits[i].track.title} — {hits[i].track.artist}",
    )
    hit = hits[selected]
    track = hit.track
    st.subheader(f"Why this track scored {hit.score:.3f}")
    st.caption(f"{track.artist}  ·  {track.genre or 'Unlabeled'}  ·  {track.track_id}")
    parts = dict(hit.components)
    rows = [{
        "Query term": term, "Occurrences": track.counts.get(term, 0),
        "Tracks containing term": len(index.postings.get(term, ())),
        "Contribution": parts.get(term, 0.0),
    } for term in results.terms]
    st.dataframe(rows, hide_index=True, width="stretch", column_config={
        "Contribution": st.column_config.NumberColumn(format="%.3f"),
    })
    st.caption("Repeated words add progressively less. A word found in fewer tracks carries more weight.")
    st.markdown("**Highest-weight words in this track**")
    st.text("    /    ".join(term for term, _ in track.strongest_terms(results.catalog.idf)))


def compare_genres(results: Results):
    """Show the difference between the size of a genre and its match prevalence."""
    rates = results.by_genre()
    if not rates or not rates[0].matches:
        st.info("No labeled tracks matched. The ranking still includes unlabeled tracks.")
        return
    leading = rates[0]
    largest = max(rates, key=lambda row: row.matches)
    st.subheader("How often does each genre match?")
    st.write(f"{leading.genre} has the highest match rate ({leading.rate:.1%}). "
             f"{largest.genre} has the most matching tracks ({largest.matches:,}).")
    st.caption(f"Each track counts once if any search word appears. "
               f"Only {sum(results.catalog.genres.values()):,} tracks have a genre label. "
               "This comparison includes all labeled matches across genres.")
    table = pd.DataFrame([{
        "Genre": row.genre, "Match rate": row.rate * 100,
        "Matching tracks": row.matches, "Tracks in genre": row.total,
    } for row in rates])
    st.dataframe(table, width="stretch", hide_index=True, height="content", column_config={
        "Match rate": st.column_config.ProgressColumn(
            min_value=0, max_value=100 * leading.rate, format="%.1f%%", width="large",
        ),
    })
    st.caption("The longest bar represents the highest rate for this query.")


st.set_page_config(page_title="Lyric Theme Search", page_icon="🎧", layout="centered")
st.title("Lyric Theme Search")
try:
    index = open_index(tuple((DATA / name).stat().st_mtime_ns for name in FILES))
except (ValueError, OSError) as error:
    st.error("Run python fetch_data.py from the repository, then reload this page.")
    st.caption(str(error))
    st.stop()

catalog = index.catalog
st.caption(f"{len(catalog.tracks):,} tracks from the Million Song Dataset  ·  "
           f"{len(catalog.idf):,} lyric terms  ·  {len(catalog.genres)} genres")
query = st.text_input("Search for any of these words", "home", max_chars=120,
                      placeholder="Try night train or moonlight")
results = index.search(query)
unknown = [term for term in results.terms if term not in catalog.idf]
if unknown:
    suggestions = [match for t in unknown[:3] for match in get_close_matches(t, catalog.idf, 1)]
    message = "Outside the vocabulary: " + ", ".join(unknown) + "."
    if suggestions:
        message += " Try " + " or ".join(suggestions) + "."
    st.info(message)
if not results.scores:
    st.info("Enter a lyric word such as night, dream or home to see matching tracks.")
    st.stop()

st.write(f"**{len(results.scores):,} matches** across all tracks")
ranking, details, comparison = st.tabs(["Search results", "Track details", "Compare genres"])
with ranking:
    ranked_tracks(results)
with details:
    inspect_track(results, index)
with comparison:
    compare_genres(results)
with st.expander("How search works"):
    st.write("Search matches any distinct term in the published vocabulary. "
             "The source stores stemmed word counts, so some spellings are shortened. "
             "Word order and phrase matches are unavailable.")
    st.write("For a word with count c in a track and document frequency df among N tracks, "
             "the contribution uses the natural logarithm.")
    st.latex(r"(1+\ln c)\left(1+\ln\frac{N+1}{df+1}\right)")
    st.markdown("Data from [musiXmatch](http://millionsongdataset.com/musixmatch/), "
                "[Million Song Dataset](http://millionsongdataset.com/) and "
                "[Tagtraum CD2C](https://www.tagtraum.com/msd_genre_datasets.html).")
