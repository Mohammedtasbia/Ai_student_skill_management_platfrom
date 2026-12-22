import { Component } from "react";

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: "" };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      message: error?.message || "An unexpected UI error occurred.",
    };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center p-4 bg-navy-950 text-slate-100">
          <div className="max-w-md w-full glass-card p-6 border border-rose-500/30 space-y-4 text-center">
            <h2 className="text-lg font-bold text-white">Something went wrong</h2>
            <p className="text-xs text-rose-200">{this.state.message}</p>
            <div className="flex justify-center gap-3">
              <button
                onClick={() => window.location.assign("/login")}
                className="btn-primary text-xs"
              >
                Return to Login
              </button>
              <button
                onClick={() => window.location.reload()}
                className="btn-secondary text-xs"
              >
                Reload Page
              </button>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
