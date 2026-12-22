import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { LearningResourceCenter } from "../pages/student/LearningResourceCenter";
import { roadmapApi, studyMaterialApi } from "../api/endpoints";

vi.mock("../api/endpoints", () => ({
  studyMaterialApi: {
    list: vi.fn(),
    listSubjects: vi.fn(),
    listCategories: vi.fn(),
    myDownloads: vi.fn(),
    fetchPreviewBlob: vi.fn(),
    downloadBlob: vi.fn(),
    fetchThumbnailBlob: vi.fn(),
  },
  roadmapApi: {
    listResources: vi.fn(),
  },
}));

const MOCK_MATERIALS = [
  {
    id: "mat-1",
    title: "Python Programming Notes",
    description: "Complete Python programming notes with examples.",
    subject_id: "sub-1",
    subject_name: "Programming",
    category_id: "cat-1",
    category_name: "Lecture Notes",
    topic: "Python Core",
    academic_year: "2026-2027",
    semester: "Semester 1",
    file_name: "python_notes.pdf",
    mime_type: "application/pdf",
    file_size_bytes: 4096,
    page_count: 1,
    has_thumbnail: false,
    is_published: true,
    download_count: 2,
    can_view: true,
    can_download: true,
    user_downloaded: false,
    created_at: "2026-12-17T10:00:00Z",
    updated_at: "2026-12-17T10:00:00Z",
  },
  {
    id: "mat-2",
    title: "Database Management Systems",
    description: "DBMS complete notes with diagrams.",
    subject_id: "sub-2",
    subject_name: "Database",
    category_id: "cat-1",
    category_name: "Lecture Notes",
    topic: "Normalization",
    academic_year: "2026-2027",
    semester: "Semester 2",
    file_name: "dbms_notes.pdf",
    mime_type: "application/pdf",
    file_size_bytes: 8192,
    page_count: 1,
    has_thumbnail: false,
    is_published: true,
    download_count: 0,
    can_view: true,
    can_download: true,
    user_downloaded: false,
    created_at: "2026-12-15T10:00:00Z",
    updated_at: "2026-12-15T10:00:00Z",
  },
];

describe("LearningResourceCenter & Offline Library", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    if (!globalThis.URL.createObjectURL) {
      globalThis.URL.createObjectURL = vi.fn(() => "blob:mock-url");
    } else {
      vi.spyOn(globalThis.URL, "createObjectURL").mockReturnValue("blob:mock-url");
    }
    if (!globalThis.URL.revokeObjectURL) {
      globalThis.URL.revokeObjectURL = vi.fn();
    }
    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: true,
    });

    studyMaterialApi.list.mockResolvedValue({ data: MOCK_MATERIALS });
    studyMaterialApi.listSubjects.mockResolvedValue({
      data: [
        { id: "sub-1", name: "Programming" },
        { id: "sub-2", name: "Database" },
      ],
    });
    studyMaterialApi.listCategories.mockResolvedValue({
      data: [{ id: "cat-1", name: "Lecture Notes" }],
    });
    studyMaterialApi.myDownloads.mockResolvedValue({ data: [] });
    roadmapApi.listResources.mockResolvedValue({ data: [] });
  });

  it("supports filtering, in-app PDF preview, saving offline, and reading offline without internet", async () => {
    const sampleBlob = new Blob(["%PDF-1.4\n"], { type: "application/pdf" });
    studyMaterialApi.fetchPreviewBlob.mockResolvedValue({ data: sampleBlob });
    studyMaterialApi.downloadBlob.mockResolvedValue({ data: sampleBlob });

    render(
      <MemoryRouter>
        <LearningResourceCenter initialTab="pdfs" />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Python Programming Notes")).toBeInTheDocument();
    });
    expect(screen.getByText("Database Management Systems")).toBeInTheDocument();

    // Filter by search query
    const searchInput = screen.getByPlaceholderText(/Search PDFs by title, subject or topic/i);
    fireEvent.change(searchInput, { target: { value: "Database" } });
    expect(screen.queryByText("Python Programming Notes")).not.toBeInTheDocument();
    expect(screen.getByText("Database Management Systems")).toBeInTheDocument();

    // Clear search and preview Python notes
    fireEvent.change(searchInput, { target: { value: "" } });
    const previewButtons = screen.getAllByText("Preview PDF");
    fireEvent.click(previewButtons[0]);

    await waitFor(() => {
      expect(studyMaterialApi.fetchPreviewBlob).toHaveBeenCalledWith("mat-1");
      expect(screen.getByRole("dialog")).toBeInTheDocument();
    });
    fireEvent.click(screen.getByLabelText("Close PDF preview"));

    // Save material offline
    const saveOfflineBtn = screen.getAllByTitle(/Save for Offline Reading/i)[0];
    fireEvent.click(saveOfflineBtn);

    await waitFor(() => {
      expect(studyMaterialApi.downloadBlob).toHaveBeenCalledWith("mat-1", "offline");
    });

    // Simulate going offline and opening Offline Library
    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });
    fireEvent(window, new Event("offline"));

    fireEvent.click(screen.getByRole("button", { name: /^Offline Library/i }));

    await waitFor(() => {
      expect(screen.getByText("Read Offline")).toBeInTheDocument();
    });

    // Open offline PDF without any network call
    studyMaterialApi.fetchPreviewBlob.mockClear();
    fireEvent.click(screen.getByText("Read Offline"));
    await waitFor(() => {
      expect(screen.getByText("Reading Offline")).toBeInTheDocument();
      expect(studyMaterialApi.fetchPreviewBlob).not.toHaveBeenCalled();
    });
  });
});
