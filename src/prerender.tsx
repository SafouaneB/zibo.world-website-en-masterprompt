import { renderToString } from 'react-dom/server'
import App from './App'
import { force, routes, type Route } from './router'
export { routes }
export const render = (r: Route) => { force(r); return renderToString(<App />) }
