import { useState, useCallback } from 'react';
import { queryInsights } from '../api/client';
import { QueryResponse } from '../types';

export function useQuery() {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<QueryResponse | null>(null);

  const ask = useCallback(async (sessionId: string, question: string) => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await queryInsights({ session_id: sessionId, question });
      setResponse(result);
      return result;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Query failed';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  return { ask, isLoading, error, response };
}
