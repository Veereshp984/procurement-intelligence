
from app.ai.embeddings.embedding_service import generate_embedding


def requirement_to_text(requirement):
    text = f"""
Requirement: {requirement.name}
Concept: {requirement.concept or "Not specified"}
Category: {requirement.category}
Description: {requirement.description or "Not provided"}
Value Type: {requirement.value_type}
Comparison Method: {requirement.comparison_method}
Condition: {requirement.operator or "Not specified"}
Expected Value: {requirement.expected_value}
Expected Value Data: {requirement.expected_value_data or "Not specified"}
Unit: {requirement.unit or "Not specified"}
Mandatory: {"Yes" if requirement.is_mandatory else "No"}
Evidence Required: {"Yes" if requirement.evidence_required else "No"}
"""

    return text.strip()


def embed_requirement(requirement):
    requirement_text = requirement_to_text(requirement)

    embedding = generate_embedding(requirement_text)

    return {
        "text": requirement_text,
        "embedding": embedding
    }
