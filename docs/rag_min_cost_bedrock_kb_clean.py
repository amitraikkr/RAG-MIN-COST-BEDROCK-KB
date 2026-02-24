# rag_min_cost_bedrock_kb_clean.py
#
# Clean, correct architecture diagram (AWS) for minimal-cost production RAG using
# Amazon Bedrock Knowledge Bases + Aurora PostgreSQL (pgvector) + DynamoDB cache.

from diagrams import Diagram, Cluster, Edge
from diagrams.aws.compute import Lambda
from diagrams.aws.network import APIGateway
from diagrams.aws.security import Cognito, WAF
from diagrams.aws.database import Dynamodb, RDS
from diagrams.aws.storage import S3
from diagrams.aws.integration import Eventbridge
from diagrams.aws.management import Cloudwatch, Cloudtrail
from diagrams.aws.ml import Bedrock
from diagrams.onprem.client import Users  # ✅ FIX: user must be a Node

graph_attr = {
    "fontsize": "18",
    "bgcolor": "white",
    "pad": "0.25",
    "splines": "spline",
    "nodesep": "0.5",
    "ranksep": "0.6",
}

node_attr = {"fontsize": "12"}
edge_attr = {"fontsize": "10"}

with Diagram(
    "minimal-cost-rag-bedrock-kb-clean",
    filename="minimal-cost-rag-bedrock-kb-clean",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
    node_attr=node_attr,
    edge_attr=edge_attr,
):

    # ✅ FIX: Must be a Node, not a string
    user = Users("Web / Mobile User")

    # -------------------------
    # Edge + Auth
    # -------------------------
    with Cluster("Edge + Auth"):
        waf = WAF("AWS WAF\n(optional)")
        cognito = Cognito("Amazon Cognito\nUser Pool (JWT)")
        api = APIGateway("API Gateway\nHTTP API")

        user >> Edge(label="HTTPS", color="black") >> waf >> cognito >> api

    # -------------------------
    # RAG API (Serverless)
    # -------------------------
    with Cluster("RAG API (Serverless)"):
        rag_lambda = Lambda("Lambda\nRAG Orchestrator")
        cache = Dynamodb("DynamoDB\nAnswer Cache (TTL)")

        api >> Edge(label="invoke", color="black") >> rag_lambda
        rag_lambda >> Edge(label="cache get/put", color="gray") >> cache

    # -------------------------
    # Amazon Bedrock
    # -------------------------
    with Cluster("Amazon Bedrock"):
        kb = Bedrock("Knowledge Base\nRetrieve / RetrieveAndGenerate")
        guardrails = Bedrock("Guardrails\n(optional)")
        fm = Bedrock("Foundation Model\nText Generation")

        # Query-time flow
        rag_lambda >> Edge(label="RetrieveAndGenerate", color="blue") >> kb
        kb >> Edge(label="context", color="blue") >> guardrails
        guardrails >> Edge(label="invoke", color="blue") >> fm
        fm >> Edge(label="answer", color="blue") >> rag_lambda

    # -------------------------
    # Vector Store (ONE instance)
    # -------------------------
    with Cluster("Vector Store (Minimal-Cost Default)"):
        aurora = RDS("Aurora PostgreSQL\nServerless v2\n(pgvector)")

    # Retrieval happens from KB to the vector store
    kb >> Edge(label="vector search", color="darkgreen") >> aurora

    # -------------------------
    # Content Store + Ingestion
    # -------------------------
    with Cluster("Content Store + Ingestion"):
        docs = S3("S3\nDocuments")
        bus = Eventbridge("EventBridge")
        ingest_lambda = Lambda("Lambda\nPre-clean / De-dupe\nTrigger KB Ingestion")

        docs >> Edge(label="object created/updated", color="brown") >> bus
        bus >> Edge(label="trigger", color="brown") >> ingest_lambda

        # Ingestion job starts against the Knowledge Base
        ingest_lambda >> Edge(label="start KB ingestion job", color="brown") >> kb

        # Logical upsert path (dashed) to show vectors land in the store
        kb >> Edge(label="upsert vectors", color="brown", style="dashed") >> aurora

    # -------------------------
    # Observability + Audit
    # -------------------------
    with Cluster("Observability + Audit"):
        cw = Cloudwatch("CloudWatch\nLogs/Metrics")
        ct = Cloudtrail("CloudTrail\nAPI Audit")

        api >> Edge(label="access logs", color="purple") >> cw
        rag_lambda >> Edge(label="logs/metrics", color="purple") >> cw
        ingest_lambda >> Edge(label="logs/metrics", color="purple") >> cw

        kb >> Edge(style="dashed", color="purple") >> ct
        fm >> Edge(style="dashed", color="purple") >> ct

    # Response path clarity
    rag_lambda >> Edge(label="response", color="black") >> api