import React from 'react';
import {Composition} from 'remotion';
import {InfectionVideo} from './InfectionVideo';
import {PHONE_HEIGHT, PHONE_WIDTH} from './plagues';

export const Root = () => {
  return (
    <Composition
      id="InfectionVideo"
      component={InfectionVideo}
      durationInFrames={60 * 60}
      fps={60}
      width={PHONE_WIDTH}
      height={PHONE_HEIGHT}
      defaultProps={{plagueId: 'sporefall'}}
    />
  );
};
