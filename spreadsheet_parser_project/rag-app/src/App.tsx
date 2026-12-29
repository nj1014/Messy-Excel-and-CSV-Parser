import './App.css'
import { FileUpload, Retrieval } from './logic';
import { useState } from 'react';

function App() {
  const [state, changeState] = useState<Boolean>(true);

  return (
    <>
      <section id="center">
        <div>
          <h1>Parsival</h1>
          <h2>Parse your files with ease</h2>
        </div>
      </section>

      <section id="modes">
        <div id="docs" onClick={() => changeState(false)}>
          <h2>Uploading + Parsing</h2>
          <p>Upload your files to parse</p>
        </div>
        <div id="social" onClick={() => changeState(true)}>
          <h2>Data Retrieval</h2>
          <p>Type in prompts to retrieve requested data</p>
        </div>
      </section>
      {state == true ? (
      <Retrieval/>) : (<FileUpload />)}

    </>
  )
}

export default App
