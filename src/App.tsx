
import MapView from "./components/MapView";

function App() {
  return (
    <div className="app">
      <header className="header">
        <h1>RestTO</h1>
        <p>Find your place to rest in Toronto.</p>
      </header>

      <main className="map-wrapper">
        <MapView />
      </main>
    </div>
  );
}

export default App;
