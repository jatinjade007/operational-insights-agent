import { useState } from 'react';
import { FileUpload } from './components/FileUpload';
import { DataPreview } from './components/DataPreview';
import { QueryInput } from './components/QueryInput';
import { ResponsePanel } from './components/ResponsePanel';
import { useUpload } from './hooks/useUpload';
import { useQuery } from './hooks/useQuery';
import { QueryResponse } from './types';

function App() {
  const { upload, isLoading: uploadLoading, error: uploadError, session } = useUpload();
  const { ask, isLoading: queryLoading, error: queryError, response } = useQuery();
  const [history, setHistory] = useState<Array<{ question: string; response: QueryResponse }>>([]);

  const handleFileSelect = async (file: File) => {
    await upload(file);
  };

  const handleQuery = async (question: string) => {
    if (!session) return;
    try {
      const result = await ask(session.session_id, question);
      if (result) {
        setHistory((prev) => [{ question, response: result }, ...prev]);
      }
    } catch {
      // error is handled by the hook
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-5xl mx-auto px-4 py-4">
          <h1 className="text-xl font-semibold text-gray-900">Operational Insights Assistant</h1>
          <p className="text-sm text-gray-500">Upload operational data and ask questions to get AI-powered insights</p>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-6 space-y-6">
        {/* Upload Section */}
        <section>
          <FileUpload
            onSuccess={() => {}}
            isLoading={uploadLoading}
            error={uploadError}
            onFileSelect={handleFileSelect}
          />
        </section>

        {/* Data Preview */}
        {session && (
          <section>
            <DataPreview
              columns={session.columns}
              preview={session.preview}
              filename={session.filename}
              rowCount={session.row_count}
            />
          </section>
        )}

        {/* Query Section */}
        <section>
          <QueryInput
            onSubmit={handleQuery}
            isLoading={queryLoading}
            disabled={!session}
          />
          {queryError && (
            <p className="mt-2 text-sm text-red-600">{queryError}</p>
          )}
        </section>

        {/* Results */}
        {response && (
          <section>
            <ResponsePanel response={response} />
          </section>
        )}

        {/* History */}
        {history.length > 1 && (
          <section>
            <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wide mb-3">Previous Queries</h3>
            <div className="space-y-4">
              {history.slice(1).map((item, i) => (
                <div key={i} className="bg-white rounded-lg border border-gray-200 p-4">
                  <p className="text-sm font-medium text-gray-700 mb-2">Q: {item.question}</p>
                  <p className="text-sm text-gray-600">{item.response.answer}</p>
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
