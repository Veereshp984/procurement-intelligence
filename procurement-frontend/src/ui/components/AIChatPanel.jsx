
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Bot,
  Send,
  Trash2,
  Copy,
  Check,
  Sparkles,
  User,
  FileText,
  ChevronDown,
} from "lucide-react";
import useProcurementChat from "../../hooks/useProcurementChat";

function formatCitations(text) {
  return String(text || "").replace(
    /(?:\[|【)Evaluation Source\s+(\d+)(?:\]|】)/gi,
    (_, number) =>
      `[Evaluation Source ${number}](#evaluation-source-${number})`
  );
}

function getCitedSources(sources, answer) {
  if (!sources?.length || !answer) return [];

  const citedNumbers = new Set(
    [...String(answer).matchAll(
      /(?:\[|【)Evaluation Source\s+(\d+)(?:\]|】)/gi
    )].map((match) => Number(match[1]))
  );

  return sources.filter((source) => {
    const match = source.citation?.match(/Evaluation Source\s+(\d+)/i);

    return match && citedNumbers.has(Number(match[1]));
  });
}

function SourceCard({ source }) {
  const citationNumber = Number(
    source.citation.match(/Evaluation Source\s+(\d+)/i)?.[1]
  );

  const isEvaluation = source.source_type === "evaluation";
  const isPassed = source.result?.toLowerCase() === "pass";
  const isFailed = source.result?.toLowerCase() === "fail";

  return (
    <details
      id={`evaluation-source-${citationNumber}`}
      className="group scroll-mt-5 rounded-xl border border-gray-200 bg-white"
    >
      <summary className="flex cursor-pointer list-none items-center gap-3 p-3">
        <div className="rounded-lg bg-blue-50 p-2">
          <FileText size={16} className="text-blue-700" />
        </div>

        <div className="min-w-0 flex-1">
          <p className="text-xs font-semibold text-gray-800">
            {source.citation}
          </p>

          <p className="mt-1 truncate text-xs text-gray-500">
            {source.vendor_name || "Vendor"}
            {source.requirement
              ? ` · ${source.requirement}`
              : " · Vendor evaluation summary"}
          </p>
        </div>

        {source.result && (
          <span
            className={`rounded-full px-2 py-1 text-xs font-medium ${
              isPassed
                ? "bg-green-50 text-green-700"
                : isFailed
                ? "bg-red-50 text-red-700"
                : "bg-gray-100 text-gray-600"
            }`}
          >
            {source.result}
          </span>
        )}

        <ChevronDown
          size={16}
          className="shrink-0 text-gray-400 transition-transform group-open:rotate-180"
        />
      </summary>

      <div className="space-y-3 border-t border-gray-100 bg-gray-50/70 p-3">
        {isEvaluation ? (
          <>
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-lg bg-white p-3">
                <p className="text-xs text-gray-500">Overall Score</p>
                <p className="mt-1 text-sm font-semibold text-gray-900">
                  {source.overall_score ?? "Not available"}%
                </p>
              </div>

              <div className="rounded-lg bg-white p-3">
                <p className="text-xs text-gray-500">Recommendation</p>
                <p className="mt-1 text-sm font-semibold text-gray-900">
                  {source.recommendation || "Not available"}
                </p>
              </div>
            </div>

            {source.summary && (
              <div>
                <p className="text-xs font-semibold text-gray-500">
                  Evaluation Summary
                </p>
                <p className="mt-1 text-sm leading-6 text-gray-700">
                  {source.summary}
                </p>
              </div>
            )}
          </>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-lg bg-white p-3">
                <p className="text-xs font-semibold text-gray-500">
                  Expected
                </p>
                <p className="mt-1 wrap-break-word text-sm text-gray-800">
                  {source.expected || "Not available"}
                </p>
              </div>

              <div className="rounded-lg bg-white p-3">
                <p className="text-xs font-semibold text-gray-500">
                  Actual
                </p>
                <p className="mt-1 wrap-break-word text-sm text-gray-800">
                  {source.actual || "Not available"}
                </p>
              </div>
            </div>

            {source.explanation && (
              <div>
                <p className="text-xs font-semibold text-gray-500">
                  Evaluation Explanation
                </p>
                <p className="mt-1 text-sm leading-6 text-gray-700">
                  {source.explanation}
                </p>
              </div>
            )}

            {source.evidence_text && (
              <div>
                <p className="text-xs font-semibold text-gray-500">
                  Supporting Evidence
                </p>
                <p className="mt-1 whitespace-pre-wrap wrap-break-word rounded-lg border border-gray-200 bg-white p-3 text-sm leading-6 text-gray-700">
                  {source.evidence_text}
                </p>
              </div>
            )}
          </>
        )}
      </div>
    </details>
  );
}

function renderSources(sources, answer) {
  const citedSources = getCitedSources(sources, answer);

  if (!citedSources.length) return null;

  const groupedSources = citedSources.reduce((groups, source) => {
    const vendor = source.vendor_name || "Other Sources";

    if (!groups[vendor]) {
      groups[vendor] = [];
    }

    groups[vendor].push(source);

    return groups;
  }, {});

  const vendorGroups = Object.entries(groupedSources).map(
    ([vendor, vendorSources]) => ({
      vendor,
      sources: vendorSources.sort((a, b) => {
        if (a.source_type === "evaluation") return -1;
        if (b.source_type === "evaluation") return 1;
        return 0;
      }),
    })
  );

  return (
    <div className="mt-5 border-t border-gray-100 pt-4">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FileText size={16} className="text-blue-600" />
          <h4 className="text-sm font-semibold text-gray-800">
            Sources and Evidence
          </h4>
        </div>

        <span className="rounded-full bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-700">
          {citedSources.length} cited
        </span>
      </div>

      <div className="space-y-3">
        {vendorGroups.map(({ vendor, sources: vendorSources }) => {
          const summary = vendorSources.find(
            (source) => source.source_type === "evaluation"
          );

          const requirementSources = vendorSources.filter(
            (source) => source.source_type !== "evaluation"
          );

          const passed = requirementSources.filter(
            (source) => source.result?.toLowerCase() === "pass"
          ).length;

          const failed = requirementSources.filter(
            (source) => source.result?.toLowerCase() === "fail"
          ).length;

          return (
            <div
              key={vendor}
              className="overflow-hidden rounded-xl border border-gray-200 bg-white"
            >
              <div className="flex items-center justify-between gap-3 bg-gray-50 px-3 py-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-gray-800">
                    {vendor}
                  </p>

                  <p className="mt-1 text-xs text-gray-500">
                    {vendorSources.length} cited sources
                    {requirementSources.length > 0 &&
                      ` · ${passed} passed · ${failed} failed`}
                  </p>
                </div>

                {summary && (
                  <span
                    className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-medium ${
                      summary.recommendation === "Meets Requirements"
                        ? "bg-green-100 text-green-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {summary.recommendation}
                  </span>
                )}
              </div>

              <div className="space-y-3 p-3">
                {summary && (
                  <div>
                    <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
                      Overall Evaluation
                    </p>

                    <SourceCard source={summary} />
                  </div>
                )}

                {requirementSources.length > 0 && (
                  <details className="group rounded-lg border border-gray-200">
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-3">
                      <span className="text-xs font-semibold text-gray-700">
                        Requirement-level Evidence ({requirementSources.length})
                      </span>

                      <ChevronDown
                        size={16}
                        className="shrink-0 text-gray-400 transition-transform group-open:rotate-180"
                      />
                    </summary>

                    <div className="space-y-2 border-t border-gray-100 bg-gray-50/50 p-2">
                      {requirementSources.map((source) => (
                        <SourceCard
                          key={source.citation}
                          source={source}
                        />
                      ))}
                    </div>
                  </details>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function AIChatPanel({ sessionId }) {
  const {
    messages,
    isLoading,
    error,
    sendMessage,
    clearMessages,
  } = useProcurementChat(sessionId);

  const [message, setMessage] = useState("");
  const [copiedId, setCopiedId] = useState(null);

  async function handleSubmit(event) {
    event.preventDefault();

    if (!message.trim() || isLoading) return;

    const question = message.trim();
    setMessage("");

    await sendMessage(question);
  }

  async function handleCopy(msg) {
    try {
      await navigator.clipboard.writeText(msg.text || "");
      setCopiedId(msg.id);

      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.error("Failed to copy response:", err);
    }
  }

  return (
    <div className="flex min-h-162.5 flex-col overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-gray-200 px-5 py-4">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-linear-to-br from-blue-600 to-indigo-600">
            <Sparkles size={22} className="text-white" />
          </div>

          <div>
            <h2 className="font-semibold text-gray-900">
              Procurement AI Assistant
            </h2>

            <div className="mt-1 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-green-500" />
              <p className="text-xs text-gray-500">
                RAG-powered procurement analyst
              </p>
            </div>
          </div>
        </div>

        <button
          type="button"
          onClick={clearMessages}
          disabled={isLoading || messages.length === 0}
          title="Clear conversation"
          className="rounded-lg p-2.5 text-gray-500 transition-colors hover:bg-red-50 hover:text-red-600 disabled:opacity-40"
        >
          <Trash2 size={19} />
        </button>
      </div>

      <div className="flex flex-1 flex-col gap-6 overflow-y-auto bg-gray-50/70 p-5">
        {messages.length === 0 && (
          <div className="flex flex-1 flex-col items-center justify-center py-12 text-center">
            <div className="mb-5 flex h-20 w-20 items-center justify-center rounded-3xl bg-linear-to-br from-blue-600 to-indigo-600 shadow-lg shadow-blue-100">
              <Bot size={38} className="text-white" />
            </div>

            <h3 className="text-xl font-bold text-gray-900">
              Your Procurement AI Analyst
            </h3>

            <p className="mt-2 max-w-md text-sm leading-6 text-gray-500">
              Ask questions about vendor quotations, RFQ requirements,
              evaluation results, disqualifications and procurement
              recommendations.
            </p>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex w-full gap-3 ${
              msg.sender === "user" ? "justify-end" : "justify-start"
            }`}
          >
            {msg.sender === "assistant" && (
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-100">
                <Bot size={19} className="text-blue-700" />
              </div>
            )}

            <div
              className={`max-w-[90%] min-w-0 rounded-2xl px-4 py-3 ${
                msg.sender === "user"
                  ? "rounded-tr-sm bg-blue-600 text-white"
                  : "rounded-tl-sm border border-gray-200 bg-white text-gray-700 shadow-sm"
              }`}
            >
              <div className="mb-3 flex items-center justify-between gap-4">
                <span
                  className={`text-xs font-semibold ${
                    msg.sender === "user"
                      ? "text-blue-100"
                      : "text-gray-500"
                  }`}
                >
                  {msg.sender === "user" ? "You" : "Procurement AI"}
                </span>

                {msg.sender === "assistant" && (
                  <button
                    type="button"
                    onClick={() => handleCopy(msg)}
                    title="Copy response"
                    className="rounded-md p-1 text-gray-400 hover:bg-gray-100 hover:text-blue-600"
                  >
                    {copiedId === msg.id ? (
                      <Check size={15} className="text-green-600" />
                    ) : (
                      <Copy size={15} />
                    )}
                  </button>
                )}
              </div>

              {msg.sender === "user" ? (
                <p className="whitespace-pre-wrap wrap-break-word text-sm leading-6">
                  {msg.text}
                </p>
              ) : (
                <div className="max-w-full wrap-break-word text-sm leading-7 text-gray-700 [&_h2]:mb-3 [&_h2]:mt-5 [&_h2]:text-xl [&_h2]:font-bold [&_h2]:text-gray-900 [&_h3]:mb-2 [&_h3]:mt-5 [&_h3]:text-lg [&_h3]:font-semibold [&_h3]:text-gray-900 [&_h4]:mb-2 [&_h4]:mt-4 [&_h4]:font-semibold [&_h4]:text-gray-900 [&_p]:my-3 [&_ul]:my-3 [&_ul]:list-disc [&_ul]:space-y-1 [&_ul]:pl-5 [&_ol]:my-3 [&_ol]:list-decimal [&_ol]:space-y-1 [&_ol]:pl-5 [&_strong]:font-semibold [&_strong]:text-gray-900 [&_blockquote]:my-3 [&_blockquote]:border-l-4 [&_blockquote]:border-blue-300 [&_blockquote]:pl-4 [&_table]:w-full [&_table]:border-collapse [&_th]:border [&_th]:border-gray-200 [&_th]:bg-gray-50 [&_th]:p-2 [&_th]:text-xs [&_th]:font-semibold [&_th]:text-gray-700 [&_td]:border [&_td]:border-gray-200 [&_td]:p-2 [&_td]:text-xs [&_a]:font-medium [&_a]:text-blue-600 [&_a]:no-underline hover:[&_a]:underline [&_hr]:my-4 [&_hr]:border-gray-200">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      a: ({ href, children }) => {
                        if (href?.startsWith("#evaluation-source-")) {
                          return (
                            <a
                              href={href}
                              className="inline-flex items-center rounded-md bg-blue-50 px-1.5 py-0.5 text-xs font-semibold text-blue-700 hover:bg-blue-100"
                            >
                              {children}
                            </a>
                          );
                        }

                        return (
                          <a
                            href={href}
                            target="_blank"
                            rel="noreferrer"
                          >
                            {children}
                          </a>
                        );
                      },

                      table: ({ children }) => (
                        <div className="my-4 w-full overflow-x-auto rounded-lg border border-gray-200">
                          <table className="min-w-full">
                            {children}
                          </table>
                        </div>
                      ),

                      code: ({ children, className }) => (
                        <code
                          className={`${className || ""} rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-800`}
                        >
                          {children}
                        </code>
                      ),
                    }}
                  >
                    {formatCitations(msg.text)}
                  </ReactMarkdown>
                </div>
              )}

              {msg.sender === "assistant" &&
                renderSources(msg.sources, msg.text)}
            </div>

            {msg.sender === "user" && (
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gray-200">
                <User size={18} className="text-gray-600" />
              </div>
            )}
          </div>
        ))}

        {isLoading && (
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-100">
              <Bot size={19} className="text-blue-700" />
            </div>

            <div className="rounded-xl border border-gray-200 bg-white px-4 py-3 shadow-sm">
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 animate-bounce rounded-full bg-blue-600" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-blue-600 [animation-delay:150ms]" />
                <span className="h-2 w-2 animate-bounce rounded-full bg-blue-600 [animation-delay:300ms]" />

                <span className="ml-2 text-xs text-gray-500">
                  Analyzing procurement data...
                </span>
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}
      </div>

      <div className="border-t border-gray-200 bg-white p-4">
        <form onSubmit={handleSubmit}>
          <div className="flex items-end gap-3 rounded-xl border border-gray-200 bg-gray-50 p-2 focus-within:border-blue-400 focus-within:ring-2 focus-within:ring-blue-50">
            <textarea
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  handleSubmit(event);
                }
              }}
              placeholder="Ask about vendors, RFQ requirements or procurement decisions..."
              disabled={isLoading}
              rows={2}
              className="max-h-32 min-h-12 flex-1 resize-y bg-transparent px-3 py-2 text-sm text-gray-800 outline-none placeholder:text-gray-400"
            />

            <button
              type="submit"
              disabled={!message.trim() || isLoading}
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white transition-colors hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Send size={18} />
            </button>
          </div>

          <p className="mt-2 text-center text-xs text-gray-400">
            Verify AI-generated answers against the original procurement
            documents. Press Enter to send · Shift + Enter for a new line
          </p>
        </form>
      </div>
    </div>
  );
}

export default AIChatPanel;
