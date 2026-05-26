import { useState, useEffect } from "react";
import { Header } from "./components/Header";
import { StepUpload } from "./components/StepUpload";
import { StepEvaluate } from "./components/StepEvaluate";
import { StepDefend } from "./components/StepDefend";
import { JobsSidebar } from "./components/JobsSidebar";
import { ReportModal } from "./components/ReportModal";
import { AuthScreen } from "./components/AuthScreen";
import { LoginModal } from "./components/LoginModal";
import { Stepper } from "./components/ui/Stepper";
import { SpinnerIcon } from "./components/ui/Icons";
import { AuthProvider } from "./context/AuthContext";
import { useAuth } from "./context/useAuth";
import { useJobs } from "./useJobs";
import { loadSession, saveSession, clearSession } from "./utils/session";

function AppContent() {
  const { jobs, addJob, removeDefendForSession, clearCompleted, clearAll } = useJobs();
  const { mustSignIn, loading: authLoading } = useAuth();
  const [step, setStep] = useState(() => loadSession()?.step || "upload");
  const [uploadedFiles, setUploadedFiles] = useState(() => loadSession()?.uploadedFiles || null);
  const [evalJob, setEvalJob] = useState(() => {
    const saved = loadSession();
    return saved?.evalJobId ? { job_id: saved.evalJobId } : null;
  });
  const [activeReport, setActiveReport] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);


  useEffect(() => {
    if (!uploadedFiles) {
      clearSession();
      return;
    }
    saveSession({
      uploadedFiles,
      step,
      evalJobId: evalJob?.job_id ?? null,
    });
  }, [uploadedFiles, step, evalJob]);

  const runningCount = jobs.filter(
    (j) => j.status === "queued" || j.status === "running"
  ).length;

  function onUploaded(files) {
    setUploadedFiles({ ...files, sessionId: crypto.randomUUID() });
    setEvalJob(null);
    setStep("evaluate");
  }

  function jobMeta() {
    if (!uploadedFiles) return {};
    return {
      sessionId: uploadedFiles.sessionId,
      modelId: uploadedFiles.modelId,
      configId: uploadedFiles.configId,
    };
  }

  function onEvalSubmitted(job) {
    addJob(job, jobMeta());
    setEvalJob(job);
    setStep("results");
  }

  function onDefendSubmitted(job) {
    addJob(job, jobMeta());
  }

  function reset() {
    setUploadedFiles(null);
    setEvalJob(null);
    setStep("upload");
    clearSession();
  }

  function handleStepNavigate(target) {
    if (target === "upload") setStep("upload");
    else if (target === "evaluate" && uploadedFiles) setStep("evaluate");
  }

  if (authLoading) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-3 text-slate-400">
        <SpinnerIcon className="w-8 h-8 text-cyan-400" />
        <p className="text-sm">Starting platform…</p>
      </div>
    );
  }

  if (mustSignIn) {
    return <AuthScreen />;
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Header runningCount={runningCount} onOpenJobs={() => setSidebarOpen(true)} />

      <main className="flex-1 w-full max-w-6xl mx-auto px-4 sm:px-6 py-6 sm:py-10 pb-safe">
        <div className="mb-8 animate-fade-in">
          <Stepper current={step} onNavigate={handleStepNavigate} />
        </div>

        <div key={step} className="animate-slide-up">
          {step === "upload" && <StepUpload onUploaded={onUploaded} />}
          {step === "evaluate" && uploadedFiles && (
            <StepEvaluate
              uploadedFiles={uploadedFiles}
              onSubmitted={onEvalSubmitted}
              onBack={() => setStep("upload")}
            />
          )}
          {step === "results" && uploadedFiles && (
            <StepDefend
              uploadedFiles={uploadedFiles}
              evalJob={evalJob}
              jobs={jobs}
              onDefendSubmitted={onDefendSubmitted}
              onRerunDefend={() => removeDefendForSession(uploadedFiles?.sessionId)}
              onViewReport={setActiveReport}
              onReset={reset}
            />
          )}
        </div>
      </main>

      <footer className="border-t border-surface-border/60 py-4 px-4 text-center text-xs text-gray-600">
        Uploads & job history stored in SQL · live queue in Redis · sign-in via Firebase
      </footer>

      <JobsSidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        jobs={jobs}
        onViewReport={setActiveReport}
        clearCompleted={clearCompleted}
        clearAll={clearAll}
      />

      {activeReport && (
        <ReportModal job={activeReport} onClose={() => setActiveReport(null)} />
      )}

      <LoginModal />
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
