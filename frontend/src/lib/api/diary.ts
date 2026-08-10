import type { DiarySessionCreateRequest, DiarySessionCreateResponse, 
    PolishSelectionRequest, PolishSelectionResponse, ApiErrorResponse } from "../../types/schemas"

const BASE_URL = import.meta.env.VITE_API_BASE_URL

export class ApiError extends Error {
    status: number
    constructor(status: number, detail: string) {
        super(detail);  // pass the error message to the base Error class
        this.status = status;
    }
}

//TResponse is a generic type parameter to check the type of the response from the API.
async function request<TResponse>(path: string, body: unknown): Promise<TResponse> {
  const response = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    const errorBody: ApiErrorResponse = await response.json()
    throw new ApiError(response.status, errorBody.detail)
  }

  return response.json()
}

export function createDiarySession(original_text: string) {
    return request<DiarySessionCreateResponse>(
        "/api/v1/diary-sessions/", 
        {original_text,} satisfies DiarySessionCreateRequest)  // satisfies is a TypeScript operator that checks if the object on the left satisfies the type on the right. 
}

export function selectPolish(session_id: string, selected_polish: string) {
    return request<PolishSelectionResponse>(
        `/api/v1/diary-sessions/${session_id}/polish-selection`,
        {selected_polish} satisfies PolishSelectionRequest
    )
}