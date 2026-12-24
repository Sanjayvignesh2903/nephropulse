import { Component, type ErrorInfo, type ReactNode } from 'react'
import { CircleAlert } from 'lucide-react'
import { EmptyState } from './EmptyState'
import { Button } from './Button'

interface State {
  error: Error | null
}

export class PageErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error(error, info.componentStack)
  }

  render(): ReactNode {
    if (!this.state.error) return this.props.children
    return (
      <EmptyState
        icon={CircleAlert}
        title="This page hit a problem"
        hint={this.state.error.message || 'Reload the page and try the last step again.'}
        action={<Button onClick={() => this.setState({ error: null })}>Try again</Button>}
      />
    )
  }
}
