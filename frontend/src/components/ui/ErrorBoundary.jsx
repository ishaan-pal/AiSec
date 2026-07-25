import { Component } from "react";

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <div className="min-h-[40vh] flex items-center justify-center p-6">
          <div className="glass-panel rounded-2xl max-w-md w-full p-8 text-center">
            <p className="text-lg font-semibold text-white mb-2">Something went wrong</p>
            <p className="text-sm text-gray-400 mb-6">
              {this.state.error.message || "An unexpected error occurred."}
            </p>
            <button
              type="button"
              className="btn-primary"
              onClick={() => {
                this.setState({ error: null });
                window.location.reload();
              }}
            >
              Reload app
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
