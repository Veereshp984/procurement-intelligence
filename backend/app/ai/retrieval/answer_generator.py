
import re

from groq import Groq

from app.core.config import settings
from app.core.llm_service import create_chat_completion

client = Groq(api_key=settings.GROQ_API_KEY)

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "do", "does",
    "did", "what", "which", "who", "when", "where", "why", "how",
    "can", "could", "would", "should", "will", "shall", "i", "we",
    "you", "they", "he", "she", "it", "my", "your", "our", "their",
    "in", "on", "at", "of", "for", "to", "from", "with", "by",
    "and", "or", "but", "about", "please", "tell", "show", "give",
    "explain", "compare", "comparison", "list", "find", "get",
    "vendor", "vendors", "supplier", "suppliers", "procurement"
}

CONTEXT_CHAR_LIMIT = 18000


def get_query_terms(query: str) -> set[str]:
    return {
        word for word in re.findall(r"[a-z0-9]+", query.lower())
        if len(word) > 2 and word not in STOP_WORDS
    }


def is_query_relevant(
    query: str,
    retrieved_chunks: list[dict],
    evaluation_context: str,
    evaluation_sources: list[dict]
) -> bool:
    query_terms = get_query_terms(query)

    if not query_terms:
        return bool(retrieved_chunks or evaluation_context or evaluation_sources)

    searchable_parts = []

    for chunk in retrieved_chunks:
        searchable_parts.append(str(chunk.get("content", "")))
        searchable_parts.append(str(chunk.get("filename", "")))

    searchable_parts.append(evaluation_context)

    for source in evaluation_sources:
        searchable_parts.extend(
            str(value)
            for value in source.values()
            if value is not None
        )

    searchable_text = " ".join(searchable_parts).lower()

    return any(term in searchable_text for term in query_terms)


def limit_context(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text

    return text[:max_chars] + "\n[Context truncated to fit the available token budget.]"

def generate_answer(
    query: str,
    retrieved_chunks: list[dict],
    evaluation_context: str = "",
    evaluation_sources: list[dict] | None = None
):
    evaluation_sources = evaluation_sources or []

    if not retrieved_chunks and not evaluation_context and not evaluation_sources:
        return {
            "answer": (
                "## Information Not Available\n\n"
                "I could not find relevant information in the uploaded "
                "documents, manual requirements, or vendor evaluations."
            ),
            "sources": []
        }

    context_parts = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        source_type = chunk["source_type"]

        if source_type == "document":
            source_reference = f"Document ID: {chunk['document_id']}"
        else:
            source_reference = f"Requirement ID: {chunk['requirement_id']}"

        context_parts.append(
            f"""
[Source {index}]
Source Type: {source_type}
{source_reference}
Chunk Index: {chunk.get('chunk_index')}
Filename: {chunk.get('filename')}
Page Start: {chunk.get('page_start')}
Page End: {chunk.get('page_end')}

Content:
{chunk.get('content', '')}
"""
        )

    context = "\n".join(context_parts)

    evaluation_source_parts = []

    for index, source in enumerate(evaluation_sources, start=1):
        evaluation_source_parts.append(
            f"""
[Evaluation Source {index}]
Source Type: {source.get('source_type')}
Vendor: {source.get('vendor_name')}
Evaluation ID: {source.get('evaluation_id')}
Requirement Evaluation ID: {source.get('requirement_evaluation_id')}
Requirement: {source.get('requirement')}
Expected: {source.get('expected')}
Actual: {source.get('actual')}
Result: {source.get('result')}
Explanation: {source.get('explanation')}
"""
        )

    evaluation_source_context = "\n".join(evaluation_source_parts)

    # Step 1: Check whether the question relates to available data
    if not is_query_relevant(
        query=query,
        retrieved_chunks=retrieved_chunks,
        evaluation_context=evaluation_context,
        evaluation_sources=evaluation_sources
    ):
        return {
            "answer": (
                "## Information Not Available\n\n"
                "Your question does not appear to be related to the "
                "information available in the uploaded procurement "
                "documents, requirements, or vendor evaluations. "
                "Please ask a question related to the available data."
            ),
            "sources": []
        }

    # Step 2: Limit context size to reduce Groq token usage
    context = limit_context(context, 10000)

    evaluation_context = limit_context(
        evaluation_context,
        4000
    )

    evaluation_source_context = limit_context(
        evaluation_source_context,
        4000
    )

    prompt = f"""
You are a professional AI Procurement Intelligence Analyst.

Your task is to answer procurement questions using ONLY the supplied
document context and vendor evaluation data.

Your answers must be accurate, structured, readable and useful for
business decision-making.

========================
STRICT FACTUAL RULES
========================

1. Never invent vendor information, prices, specifications, scores,
   requirement results or document contents.

2. If information is unavailable, explicitly state that it is unavailable.

3. Use the supplied evaluation results as the authoritative source
   for vendor eligibility, scores, rankings and requirement outcomes.

4. Do not independently recalculate or change vendor evaluation scores.

5. Distinguish carefully between:
   - Pass: The requirement was satisfied.
   - Fail: The requirement was not satisfied.
   - Unknown: There is insufficient information to determine compliance.

6. Never describe Unknown as Fail.

7. Never describe a vendor as disqualified unless the supplied
   evaluation data confirms that status.

8. Explain disqualification using the actual failed mandatory
   requirements and their recorded explanations.

9. Do not confuse a lower price with overall procurement eligibility.

10. If sources disagree, clearly identify the disagreement instead
    of silently choosing one.

========================
CITATION RULES
========================

1. Cite factual claims using the exact reference identifiers.

2. Document and requirement citations must use:
   [Source 1], [Source 2], etc.

3. Vendor evaluation citations must use:
   [Evaluation Source 1], [Evaluation Source 2], etc.

4. Never invent citation numbers.

5. Never mix the two citation numbering systems.

6. Put citations immediately after the claims they support.

7. Cite important vendor scores, prices, eligibility decisions,
   failed requirements and recommendations.

8. Only cite references that directly support the claim.

9. Do not create a fake References section or invent document names.

========================
RESPONSE FORMATTING RULES
========================

Use valid GitHub Flavored Markdown.

1. Start with a descriptive heading using ##.

2. Use ### for subsections.

3. Separate sections with blank lines.

4. Use **bold** for vendor names, important figures and decisions.

5. Use bullet points for explanations.

6. Use numbered lists for sequential recommendations.

7. When comparing multiple vendors, use a genuine Markdown table.

8. Every Markdown table MUST contain:
   - A header row.
   - A separator row containing at least three hyphens per column.
   - Consistent column counts.
   - A new line for every row.

9. Never put an entire table inside one paragraph.

10. Do not use pipe-separated text unless it is a valid Markdown table.

11. Do not use LaTeX or mathematical notation unless explicitly
    requested. Explain calculations in plain language.

12. Avoid unnecessarily long paragraphs.

========================
PROCUREMENT REPORT STRUCTURE
========================

Adapt the structure to the question. Do not force irrelevant sections.

For vendor comparison questions, prefer:

## Vendor Comparison

### Executive Summary

A short summary of the findings.

### Vendor Performance

| Vendor | Score | Eligibility | Unit Price |
|---|---:|---|---:|

Populate this table only with values supported by the supplied context.

### Vendor-wise Analysis

Explain the important findings for each vendor.

### Disqualification Analysis

Explain failed mandatory requirements and distinguish Unknown results.

### Final Recommendation

State the evaluation-supported recommendation, if available.

### Sources

Only include this section when useful. Use the actual citation
references from the supplied context.

For questions about one vendor, answer directly with relevant
requirements, evidence, results and citations instead of forcing
a full vendor comparison.

========================
DOCUMENT CONTEXT
========================

{context if context else "No document or requirement chunks retrieved."}

========================
VENDOR EVALUATION CONTEXT
========================

{evaluation_context if evaluation_context else "No vendor evaluation information available."}

========================
EVALUATION SOURCE REFERENCES
========================

{evaluation_source_context if evaluation_source_context else "No evaluation source references available."}

========================
USER QUESTION
========================

{query}

Generate a professional, factually grounded procurement analysis.
Return valid Markdown only.
"""

    try:
        
        response = create_chat_completion(
    client,
    messages=[
        {
            "role": "system",
            "content": (
                "You are a precise procurement intelligence analyst. "
                "Follow the user's supplied context, factual constraints, "
                "citation rules and Markdown formatting requirements."
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ],
    temperature=0.1,
    max_tokens=2000
)

    except Exception as exc:
        print(f"Groq API error: {exc}")

        return {
            "answer": (
                "## Unable to Generate Answer\n\n"
                "The AI service could not process your request. "
                "Please try again with a more specific question."
            ),
            "sources": []
        }
    answer = response.choices[0].message.content or ""

    answer = answer.strip()

    cited_indexes = sorted({
        int(match)
        for match in re.findall(
            r"(?<![A-Za-z])[\[【]\s*Source\s+(\d+)\s*[\]】]",
            answer,
            flags=re.IGNORECASE
        )
        if 1 <= int(match) <= len(retrieved_chunks)
    })

    cited_evaluation_indexes = sorted({
        int(match)
        for match in re.findall(
            r"[\[【]\s*Evaluation\s+Source\s+(\d+)\s*[\]】]",
            answer,
            flags=re.IGNORECASE
        )
        if 1 <= int(match) <= len(evaluation_sources)
    })

    sources = []

    for index in cited_indexes:
        chunk = retrieved_chunks[index - 1]

        sources.append({
            "citation": f"Source {index}",
            "source_type": chunk.get("source_type"),
            "document_id": chunk.get("document_id"),
            "requirement_id": chunk.get("requirement_id"),
            "filename": chunk.get("filename"),
            "chunk_index": chunk.get("chunk_index"),
            "page_start": chunk.get("page_start"),
            "page_end": chunk.get("page_end"),
            "evidence": chunk.get("content")
        })

    for index in cited_evaluation_indexes:
        source = evaluation_sources[index - 1].copy()

        source["citation"] = f"Evaluation Source {index}"

        sources.append(source)

    return {
        "answer": answer,
        "sources": sources
    }
