import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/svelte';
import ValidationResult from '../../src/lib/components/ValidationResult.svelte';

describe('ValidationResult', () => {
  it('renders unchanged status with an Open in OpenStreetMap link', () => {
    render(ValidationResult, {
      props: {
        result: {
          status: 'unchanged',
          persistent_id: 'node/2641352539@7;2026-03-12T10:15:00Z?amenity',
          element_type: 'node',
          element_id: 2641352539,
          version: 7,
          latest_child_timestamp: '2026-03-12T10:15:00Z'
        }
      }
    });

    const section = screen.getByTestId('validation-result');
    expect(section).toHaveAttribute('data-status', 'unchanged');
    expect(screen.getByTestId('status-badge')).toHaveAttribute('data-status', 'unchanged');
    const link = screen.getByTestId('osm-link') as HTMLAnchorElement;
    expect(link).toBeInTheDocument();
    expect(link.href).toBe('https://www.openstreetmap.org/node/2641352539');
  });

  it('renders changed status with old/new diff and reason chips', () => {
    render(ValidationResult, {
      props: {
        result: {
          status: 'changed',
          persistent_id: 'node/2641352539@8;2026-03-28T14:22:00Z?amenity',
          element_type: 'node',
          element_id: 2641352539,
          version: 8,
          latest_child_timestamp: '2026-03-28T14:22:00Z',
          changed_reason: {
            version_changed: true,
            child_changed: true,
            tag_changed: false
          }
        },
        submittedId: 'node/2641352539@7;2026-03-12T10:15:00Z?amenity'
      }
    });

    expect(screen.getByTestId('old-pid')).toHaveTextContent(
      'node/2641352539@7;2026-03-12T10:15:00Z?amenity'
    );
    expect(screen.getByTestId('new-pid')).toHaveTextContent(
      'node/2641352539@8;2026-03-28T14:22:00Z?amenity'
    );
    expect(screen.getByTestId('reason-version_changed')).toBeInTheDocument();
    expect(screen.getByTestId('reason-child_changed')).toBeInTheDocument();
    expect(screen.queryByTestId('reason-tag_changed')).not.toBeInTheDocument();
  });

  it('renders deleted status', () => {
    render(ValidationResult, {
      props: {
        result: {
          status: 'deleted',
          element_type: 'node',
          element_id: 2641352539
        }
      }
    });
    expect(screen.getByTestId('validation-result')).toHaveAttribute('data-status', 'deleted');
    expect(screen.getByText('node/2641352539')).toBeInTheDocument();
  });

  it('renders unknown status', () => {
    render(ValidationResult, { props: { result: { status: 'unknown' } } });
    expect(screen.getByTestId('validation-result')).toHaveAttribute('data-status', 'unknown');
  });

  it('renders malformed status', () => {
    render(ValidationResult, { props: { result: { status: 'malformed' } } });
    expect(screen.getByTestId('validation-result')).toHaveAttribute('data-status', 'malformed');
  });

  it('does not show the OpenStreetMap link for non-unchanged statuses', () => {
    render(ValidationResult, {
      props: {
        result: {
          status: 'changed',
          persistent_id: 'node/1@2',
          element_type: 'node',
          element_id: 1,
          version: 2,
          changed_reason: { version_changed: true, child_changed: false, tag_changed: false }
        }
      }
    });
    expect(screen.queryByTestId('osm-link')).not.toBeInTheDocument();
  });
});
