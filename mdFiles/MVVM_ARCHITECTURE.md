# Frontend MVVM architecture

This folder layout is the target architecture. Existing pages and clients remain
in place for now so the deployed application behavior and backend contracts do
not change during the structural migration.

```text
src/
  app/
    providers/                 # React-wide providers: router, query cache, theme
    routes/                    # URL-to-page composition and access guards
    styles/                    # Global styles and design tokens
  entities/
    user|video|frame|detection|camera-session/
      model/                   # Stable UI domain types and DTO mappers
  features/
    auth/                      # login, signup, reset, auth guard
      api/                     # NestJS auth endpoint functions
      model/                   # session state and auth ViewModels
      ui/                      # auth Views
    profile/
      api/ model/ ui/
    road-damage/
      dashboard|videos|frames|camera|admin/
        api/                   # FastAPI endpoint calls only
        model/                 # ViewModels: hooks, polling, state, mapping
        ui/                    # presentational feature components
    street-signs/
      dashboard|videos|frames|camera|admin/
        api/ model/ ui/
  widgets/
    app-shell/                 # compositions shared by multiple pages
    road-damage-navigation/
    street-signs-navigation/
  pages/                       # route-level View composition only
  shared/
    api/                       # generic HTTP configuration and errors
    lib/                       # framework-agnostic helpers
    types/                     # cross-domain utility types
    ui/                        # reusable Button, Dialog, EmptyState, etc.
```

## MVVM rules

- **View (`ui/`, `pages/`)** renders props and sends user events to a ViewModel.
  It must not call `fetch`, open a WebSocket, or interpret backend DTOs.
- **ViewModel (`model/`)** is a `useXxx` hook. It owns screen state, loading,
  errors, mutations, polling, cancellation, browser APIs, and calls to `api/`.
- **Model (`entities/*/model`)** owns canonical client types and maps unstable
  backend DTO aliases such as `id`, `_id`, and `frame_id`.
- **API (`api/`)** holds backend transport functions only. Auth endpoints stay
  under `features/auth`; road damage and street signs stay separate.
- Never alter documented API paths, payload fields, bearer-token handling, JWT
  claims, or service ownership while moving frontend code.

## Current compatibility locations

`src/lib`, `src/pages`, `src/ui/AppShell.tsx`, and `src/components` are legacy
compatibility locations. They continue to work and must be migrated feature by
feature; do not delete or move a file merely to satisfy the tree.

The already migrated parts are `app/routes`, `features/auth/ui`, protected
road-damage image rendering, and the road-damage video-detail ViewModel.
